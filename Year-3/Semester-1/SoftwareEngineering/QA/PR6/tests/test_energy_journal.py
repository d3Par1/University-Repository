"""Integration tests: EnergyManager (story UAVS-19) writes its events to the real database.

In the unit tests the journal was a FakeEventLog. Here it is PostgresEventLog, so one test goes
through the model code, the SQL of the adapter, the constraints and the triggers. Movement
(story UAVS-18) is still not implemented, therefore the navigator remains a stub.
"""
from decimal import Decimal

import pytest
from psycopg.errors import RaiseException

from tests.doubles import StubNavigator
from tests.helpers import AUCTION, rows, scalar
from uav_swarm.energy import Battery, EnergyManager, State
from uav_swarm.journal import PostgresEventLog

BASE, TARGET = (5.0, 5.0), (50.0, 5.0)
JOURNAL = ("SELECT e.step, e.event_type, e.battery_level FROM uav_event e JOIN uav u USING (uav_id)"
           " WHERE u.run_id = %s AND u.agent_no = %s ORDER BY e.event_id")
UAV_STATE = "SELECT battery_level, recharges, depleted FROM uav WHERE run_id = %s AND agent_no = %s"


@pytest.fixture
def run_id(db):
    return scalar(db, "CALL start_run(%s, %s, %s)", (AUCTION, 10, 5))


def make_manager(db, run_id, agent, level, navigator):
    return EnergyManager(agent, Battery(level), navigator, PostgresEventLog(db, run_id), base=BASE)


def test_return_and_charge_cycle_is_journaled(db, run_id):
    # TC-AG-07: (9; 5), 15 %, target (50; 5), base (5; 5)
    navigator = StubNavigator(start=(9.0, 5.0),
                              route=[((7.0, 5.0), 2.0), (BASE, 2.0), ((7.0, 5.0), 2.0)])
    manager = make_manager(db, run_id, 1, 15.0, navigator)
    manager.assign_target(TARGET)
    for step in range(1, 13):
        manager.step(step)

    assert manager.state is State.FLYING
    assert rows(db, JOURNAL, (run_id, 1)) == [
        (1, "low_battery", Decimal("15.00")), (2, "arrived_at_base", None), (11, "charged", None)]
    assert rows(db, UAV_STATE, (run_id, 1)) == [(Decimal("100.00"), 1, False)]


def test_depleted_battery_is_journaled(db, run_id):
    navigator = StubNavigator(start=(50.0, 50.0), route=[((50.0, 48.0), 2.0)])
    manager = make_manager(db, run_id, 2, 0.5, navigator)
    manager.assign_target(TARGET)
    manager.step(1)

    events = [event for _, event, _ in rows(db, JOURNAL, (run_id, 2))]
    assert events == ["low_battery", "battery_depleted"]
    assert rows(db, UAV_STATE, (run_id, 2)) == [(Decimal("0.00"), 0, True)]
    assert rows(db, UAV_STATE, (run_id, 1)) == [(Decimal("100.00"), 0, False)]    # others untouched


def test_event_of_an_unregistered_agent_is_an_error(db, run_id):
    log = PostgresEventLog(db, run_id)
    with pytest.raises(LookupError, match=f"agent 9 is not registered in run {run_id}"):
        log.record("charged", agent=9, step=1)


def test_finished_run_rejects_events_from_the_model(db, run_id):
    manager = make_manager(db, run_id, 1, 19.0, StubNavigator(start=(50.0, 50.0)))
    manager.assign_target(TARGET)
    db.execute("CALL finish_run(%s, 5, 0)", (run_id,))
    with pytest.raises(RaiseException, match="run is finished, its journal is closed"):
        with db.transaction():
            manager.step(6)
    assert rows(db, JOURNAL, (run_id, 1)) == []
