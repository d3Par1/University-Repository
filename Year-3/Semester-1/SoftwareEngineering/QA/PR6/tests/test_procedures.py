"""Stored procedures start_run and finish_run, alone and together with the triggers."""
from decimal import Decimal

import pytest
from psycopg.errors import CheckViolation, RaiseException, UniqueViolation

from tests.helpers import AUCTION, NEW_EVENT, RUN_FINISHED, RUN_OPEN, rejects, rows, scalar

RUN_RESULT = "SELECT status, steps, targets_found FROM run WHERE run_id = %s"


# ------------------------------------------------------------------ start_run
def test_start_run_creates_the_run_and_its_uavs(db):
    run_id = scalar(db, "CALL start_run(%s, %s, %s)", (AUCTION, 3, 5))      # INOUT p_run_id
    assert rows(db, "SELECT experiment_id, seed, status, steps, targets_total, targets_found"
                    " FROM run WHERE run_id = %s", (run_id,)) == [(AUCTION, 3, "running", 0, 5, 0)]
    uavs = rows(db, "SELECT agent_no, battery_level, recharges, depleted FROM uav"
                    " WHERE run_id = %s ORDER BY agent_no", (run_id,))
    assert uavs == [(n, Decimal("100.00"), 0, False) for n in (1, 2, 3)]


def test_start_run_for_an_unknown_experiment_is_an_error(db):
    rejects(db, RaiseException, "CALL start_run(999, 1, 5)", match="experiment 999 not found")


def test_start_run_with_a_repeated_seed_creates_nothing(db):
    error = rejects(db, UniqueViolation, "CALL start_run(%s, 1, 5)", (AUCTION,))
    assert error.constraint_name == "run_seed_unique"
    assert rows(db, "SELECT (SELECT count(*) FROM run), (SELECT count(*) FROM uav)") == [(4, 12)]


def test_start_run_requires_at_least_one_target(db):
    error = rejects(db, CheckViolation, "CALL start_run(%s, 3, 0)", (AUCTION,))
    assert error.constraint_name == "run_targets_total_check"


# ------------------------------------------------------------------ finish_run
def test_finish_run_stores_the_result(db):
    db.execute("CALL finish_run(%s, 150, 4)", (RUN_OPEN,))
    assert rows(db, RUN_RESULT, (RUN_OPEN,)) == [("finished", 150, 4)]
    assert scalar(db, "SELECT finished_at FROM run WHERE run_id = %s", (RUN_OPEN,)) is not None


@pytest.mark.parametrize("steps, accepted", [(200, True), (201, False)])
def test_finish_run_checks_the_step_limit(db, steps, accepted):
    if accepted:
        db.execute("CALL finish_run(%s, %s, 5)", (RUN_OPEN, steps))
        assert scalar(db, "SELECT steps FROM run WHERE run_id = %s", (RUN_OPEN,)) == 200
    else:
        rejects(db, RaiseException, "CALL finish_run(%s, %s, 5)", (RUN_OPEN, steps),
                match="steps 201 exceed the limit 200")


def test_finish_run_with_too_many_found_targets_changes_nothing(db):
    error = rejects(db, CheckViolation, "CALL finish_run(%s, 100, 6)", (RUN_OPEN,))
    assert error.constraint_name == "run_found_le_total"
    assert rows(db, RUN_RESULT, (RUN_OPEN,)) == [("running", 0, 0)]


def test_finish_run_for_an_unknown_run_is_an_error(db):
    rejects(db, RaiseException, "CALL finish_run(999, 10, 1)", match="run 999 not found")


def test_run_cannot_be_finished_twice(db):
    rejects(db, RaiseException, "CALL finish_run(%s, 100, 5)", (RUN_FINISHED,),
            match="run 1 is finished and cannot be changed")
    assert rows(db, RUN_RESULT, (RUN_FINISHED,)) == [("finished", 120, 5)]


# ------------------------------------------------------------------ the components together
def test_whole_life_cycle_of_a_run(db):
    run_id = scalar(db, "CALL start_run(%s, %s, %s)", (AUCTION, 3, 4))
    uav_id = scalar(db, "SELECT uav_id FROM uav WHERE run_id = %s AND agent_no = 2", (run_id,))
    for step, event, level in [(35, "low_battery", Decimal("19.2")), (41, "arrived_at_base", None),
                               (50, "charged", None), (77, "target_reached", None)]:
        db.execute(NEW_EVENT, (uav_id, step, event, level))
    db.execute("CALL finish_run(%s, 90, 3)", (run_id,))

    assert scalar(db, "SELECT run_success_rate(%s)", (run_id,)) == Decimal("75.00")
    assert rows(db, "SELECT battery_level, recharges FROM uav WHERE uav_id = %s", (uav_id,)) == [
        (Decimal("100.00"), 1)]
    assert rows(db, "SELECT runs, avg_steps, avg_success FROM strategy_summary()"
                    " WHERE strategy = 'auction'") == [(3, Decimal("123.3"), Decimal("85.00"))]
    rejects(db, RaiseException, NEW_EVENT, (uav_id, 95, "target_reached", None),
            match="journal is closed")
