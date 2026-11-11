"""Triggers: the run status guard, the UAV limit of a run and the journal rules."""
from decimal import Decimal

import pytest
from psycopg.errors import RaiseException

from tests.helpers import NEW_EVENT, RUN_FINISHED, RUN_OPEN, UAV_OPEN, rejects, rows, scalar

UAV_STATE = "SELECT battery_level, recharges, depleted FROM uav WHERE uav_id = %s"


# ------------------------------------------------------------------ run_status_guard
@pytest.mark.parametrize("status", ["finished", "failed"])
def test_closing_a_run_sets_the_finish_time(db, status):
    db.execute("UPDATE run SET status = %s WHERE run_id = %s", (status, RUN_OPEN))
    started, finished = rows(db, "SELECT started_at, finished_at FROM run WHERE run_id = %s",
                             (RUN_OPEN,))[0]
    assert finished is not None
    assert finished >= started


def test_running_run_can_be_updated(db):
    db.execute("UPDATE run SET steps = 10 WHERE run_id = %s", (RUN_OPEN,))
    run = rows(db, "SELECT steps, status, finished_at FROM run WHERE run_id = %s", (RUN_OPEN,))
    assert run == [(10, "running", None)]


@pytest.mark.parametrize("change", ["steps = 1", "targets_found = 0", "status = 'running'"])
def test_finished_run_cannot_be_changed(db, change):
    rejects(db, RaiseException, f"UPDATE run SET {change} WHERE run_id = %s", (RUN_FINISHED,),
            match="run 1 is finished and cannot be changed")


# ------------------------------------------------------------------ uav_limit
def test_run_cannot_exceed_its_uav_limit(db):
    rejects(db, RaiseException, "INSERT INTO uav (run_id, agent_no) VALUES (%s, 4)", (RUN_OPEN,),
            match="run 4 already has 3 UAVs")


def test_uav_can_be_replaced_within_the_limit(db):
    db.execute("DELETE FROM uav WHERE uav_id = %s", (UAV_OPEN,))
    db.execute("INSERT INTO uav (run_id, agent_no) VALUES (%s, 4)", (RUN_OPEN,))
    assert scalar(db, "SELECT count(*) FROM uav WHERE run_id = %s", (RUN_OPEN,)) == 3


# ------------------------------------------------------------------ uav_event_guard
def test_closed_run_rejects_new_events(db):
    rejects(db, RaiseException, NEW_EVENT, (1, 130, "target_reached", None),
            match="run is finished, its journal is closed")


@pytest.mark.parametrize("step, accepted", [(200, True), (201, False)])
def test_event_step_is_limited_by_the_experiment(db, step, accepted):
    event = (UAV_OPEN, step, "target_reached", None)
    if accepted:
        db.execute(NEW_EVENT, event)
    else:
        rejects(db, RaiseException, NEW_EVENT, event, match="step 201 exceeds the limit 200")


def test_events_cannot_go_back_in_time(db):
    db.execute(NEW_EVENT, (UAV_OPEN, 30, "low_battery", Decimal("18")))
    db.execute(NEW_EVENT, (UAV_OPEN, 30, "arrived_at_base", None))        # the same step is allowed
    rejects(db, RaiseException, NEW_EVENT, (UAV_OPEN, 29, "charged", None),
            match="step 29 is earlier than the last recorded step 30")
    assert scalar(db, "SELECT count(*) FROM uav_event WHERE uav_id = %s", (UAV_OPEN,)) == 2


def test_journals_of_different_uavs_are_independent(db):
    db.execute(NEW_EVENT, (UAV_OPEN, 30, "target_reached", None))
    db.execute(NEW_EVENT, (UAV_OPEN + 1, 5, "target_reached", None))    # earlier step, another UAV
    assert scalar(db, "SELECT count(*) FROM uav_event WHERE uav_id IN (%s, %s)",
                  (UAV_OPEN, UAV_OPEN + 1)) == 2


# ------------------------------------------------------------------ uav_event_apply
@pytest.mark.parametrize("event, level, expected", [
    ("low_battery", Decimal("19.5"), (Decimal("19.50"), 0, False)),
    ("charged", None, (Decimal("100.00"), 1, False)),
    ("battery_depleted", None, (Decimal("0.00"), 0, True)),
    ("arrived_at_base", None, (Decimal("55.00"), 0, False)),      # these two events
    ("target_reached", None, (Decimal("55.00"), 0, False)),       # leave the UAV as it was
])
def test_stored_event_updates_its_uav(db, event, level, expected):
    db.execute("UPDATE uav SET battery_level = 55 WHERE uav_id = %s", (UAV_OPEN,))
    db.execute(NEW_EVENT, (UAV_OPEN, 10, event, level))
    assert rows(db, UAV_STATE, (UAV_OPEN,)) == [expected]


def test_event_changes_only_its_own_uav(db):
    db.execute(NEW_EVENT, (UAV_OPEN, 10, "battery_depleted", None))
    assert rows(db, UAV_STATE, (UAV_OPEN + 1,)) == [(Decimal("100.00"), 0, False)]


def test_recharges_are_counted(db):
    for step in (20, 60, 110):
        db.execute(NEW_EVENT, (UAV_OPEN, step, "charged", None))
    assert scalar(db, "SELECT recharges FROM uav WHERE uav_id = %s", (UAV_OPEN,)) == 3
