"""Field rules: CHECK, UNIQUE, NOT NULL and foreign keys, including boundary values."""
from decimal import Decimal

import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation, NotNullViolation, UniqueViolation

from tests.helpers import (AUCTION, GREEDY, NEW_EVENT, RUN_FINISHED, RUN_OPEN, UAV_OPEN, rejects,
                           rows, scalar)

NEW_EXPERIMENT = "INSERT INTO experiment (name, strategy, uav_count) VALUES (%s, %s, %s)"
NEW_RUN = "INSERT INTO run (experiment_id, seed, targets_total) VALUES (%s, %s, %s)"


# ------------------------------------------------------------------ experiment
@pytest.mark.parametrize("strategy", ["auction", "greedy"])
def test_known_strategies_are_accepted(db, strategy):
    db.execute(NEW_EXPERIMENT, ("нова серія", strategy, 5))
    assert scalar(db, "SELECT strategy FROM experiment WHERE name = 'нова серія'") == strategy


def test_unknown_strategy_is_rejected(db):
    error = rejects(db, CheckViolation, NEW_EXPERIMENT, ("нова серія", "random", 5))
    assert error.constraint_name == "experiment_strategy_check"


@pytest.mark.parametrize("uav_count", [1, 50])
def test_uav_count_boundaries_are_accepted(db, uav_count):
    db.execute(NEW_EXPERIMENT, ("нова серія", "auction", uav_count))


@pytest.mark.parametrize("uav_count", [0, 51])
def test_uav_count_outside_the_range_is_rejected(db, uav_count):
    error = rejects(db, CheckViolation, NEW_EXPERIMENT, ("нова серія", "auction", uav_count))
    assert error.constraint_name == "experiment_uav_count_check"


def test_experiment_name_is_unique(db):
    error = rejects(db, UniqueViolation, NEW_EXPERIMENT, ("Пошук цілей: аукціон", "greedy", 3))
    assert error.constraint_name == "experiment_name_key"


def test_experiment_name_is_required(db):
    error = rejects(db, NotNullViolation, NEW_EXPERIMENT, (None, "greedy", 3))
    assert error.column_name == "name"


# ------------------------------------------------------------------ run
def test_seed_is_unique_within_an_experiment(db):
    error = rejects(db, UniqueViolation, NEW_RUN, (AUCTION, 1, 5))
    assert error.constraint_name == "run_seed_unique"


def test_same_seed_is_allowed_in_another_experiment(db):
    db.execute(NEW_RUN, (AUCTION, 7, 5))
    db.execute(NEW_RUN, (GREEDY, 7, 5))
    assert scalar(db, "SELECT count(*) FROM run WHERE seed = 7") == 2


def test_run_requires_an_existing_experiment(db):
    error = rejects(db, ForeignKeyViolation, NEW_RUN, (999, 1, 5))
    assert error.constraint_name == "run_experiment_id_fkey"


@pytest.mark.parametrize("found, accepted", [(5, True), (6, False)])
def test_found_targets_cannot_exceed_the_total(db, found, accepted):
    update = "UPDATE run SET targets_found = %s WHERE run_id = %s"
    if accepted:
        db.execute(update, (found, RUN_OPEN))
    else:
        error = rejects(db, CheckViolation, update, (found, RUN_OPEN))
        assert error.constraint_name == "run_found_le_total"


# ------------------------------------------------------------------ uav
@pytest.mark.parametrize("level", [Decimal("0"), Decimal("100")])
def test_battery_level_boundaries_are_accepted(db, level):
    db.execute("UPDATE uav SET battery_level = %s WHERE uav_id = %s", (level, UAV_OPEN))
    assert scalar(db, "SELECT battery_level FROM uav WHERE uav_id = %s", (UAV_OPEN,)) == level


@pytest.mark.parametrize("level", [Decimal("-0.01"), Decimal("100.01")])
def test_battery_level_outside_0_100_is_rejected(db, level):
    error = rejects(db, CheckViolation, "UPDATE uav SET battery_level = %s WHERE uav_id = %s",
                    (level, UAV_OPEN))
    assert error.constraint_name == "uav_battery_level_check"


def test_agent_number_is_unique_within_a_run(db):
    error = rejects(db, UniqueViolation, "UPDATE uav SET agent_no = 2 WHERE uav_id = %s",
                    (UAV_OPEN,))
    assert error.constraint_name == "uav_agent_unique"


# ------------------------------------------------------------------ uav_event
def test_unknown_event_type_is_rejected(db):
    error = rejects(db, CheckViolation, NEW_EVENT, (UAV_OPEN, 5, "landed", None))
    assert error.constraint_name == "uav_event_event_type_check"


@pytest.mark.parametrize("step, accepted", [(1, True), (0, False)])
def test_steps_are_numbered_from_one(db, step, accepted):
    if accepted:
        db.execute(NEW_EVENT, (UAV_OPEN, step, "target_reached", None))
    else:
        error = rejects(db, CheckViolation, NEW_EVENT, (UAV_OPEN, step, "target_reached", None))
        assert error.constraint_name == "uav_event_step_check"


def test_low_battery_event_requires_the_level(db):
    error = rejects(db, CheckViolation, NEW_EVENT, (UAV_OPEN, 5, "low_battery", None))
    assert error.constraint_name == "uav_event_low_battery_level"
    assert scalar(db, "SELECT battery_level FROM uav WHERE uav_id = %s", (UAV_OPEN,)) == 100


# ------------------------------------------------------------------ referential actions
def test_experiment_with_runs_cannot_be_deleted(db):
    error = rejects(db, ForeignKeyViolation, "DELETE FROM experiment WHERE experiment_id = %s",
                    (AUCTION,))
    assert error.constraint_name == "run_experiment_id_fkey"


def test_deleting_a_run_removes_its_uavs_and_events(db):
    db.execute("DELETE FROM run WHERE run_id = %s", (RUN_FINISHED,))
    left = rows(db, "SELECT (SELECT count(*) FROM uav WHERE uav_id IN (1, 2, 3)),"
                    " (SELECT count(*) FROM uav_event WHERE uav_id IN (1, 2, 3)),"
                    " (SELECT count(*) FROM uav), (SELECT count(*) FROM uav_event)")
    assert left == [(0, 0, 9, 2)]
