"""A negative test for every CHECK and FOREIGN KEY constraint of the database.

The statement of each constraint breaks only that constraint. The last test compares the list
with the system catalogue, so a new constraint without a negative test fails the suite.
"""
import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation

from tests.helpers import RUN_OPEN, UAV_OPEN, rejects, rows

EXPERIMENT = "INSERT INTO experiment (name, strategy, uav_count, max_steps) VALUES ('нова', {})"
RUN = f"UPDATE run SET {{}} WHERE run_id = {RUN_OPEN}"
UAV = f"UPDATE uav SET {{}} WHERE uav_id = {UAV_OPEN}"
EVENT = "INSERT INTO uav_event (uav_id, step, event_type, battery_level) VALUES ({})"

CHECKS = {
    "experiment_strategy_check": EXPERIMENT.format("'random', 3, 100"),
    "experiment_uav_count_check": EXPERIMENT.format("'auction', 51, 100"),
    "experiment_max_steps_check": EXPERIMENT.format("'auction', 3, 0"),
    "run_seed_check": RUN.format("seed = -1"),
    "run_status_check": RUN.format("status = 'paused'"),
    "run_steps_check": RUN.format("steps = -1"),
    "run_targets_total_check": RUN.format("targets_total = 0"),
    "run_targets_found_check": RUN.format("targets_found = -1"),
    "run_found_le_total": RUN.format("targets_found = 6"),
    "run_finished_at_set": RUN.format("finished_at = now()"),
    "uav_agent_no_check": UAV.format("agent_no = 0"),
    "uav_battery_level_check": UAV.format("battery_level = 100.01"),
    "uav_recharges_check": UAV.format("recharges = -1"),
    "uav_event_step_check": EVENT.format(f"{UAV_OPEN}, 0, 'charged', NULL"),
    "uav_event_event_type_check": EVENT.format(f"{UAV_OPEN}, 5, 'landed', NULL"),
    "uav_event_battery_level_check": EVENT.format(f"{UAV_OPEN}, 5, 'charged', 100.01"),
    "uav_event_low_battery_level": EVENT.format(f"{UAV_OPEN}, 5, 'low_battery', NULL"),
}
FOREIGN_KEYS = {
    "run_experiment_id_fkey": "INSERT INTO run (experiment_id, seed, targets_total) VALUES (999, 1, 5)",
    "uav_run_id_fkey": "INSERT INTO uav (run_id, agent_no) VALUES (999, 1)",
    "uav_event_uav_id_fkey": EVENT.format("999, 5, 'charged', NULL"),
}


@pytest.mark.parametrize("constraint", CHECKS)
def test_check_constraint_rejects_a_wrong_value(db, constraint):
    assert rejects(db, CheckViolation, CHECKS[constraint]).constraint_name == constraint


@pytest.mark.parametrize("constraint", FOREIGN_KEYS)
def test_foreign_key_rejects_an_unknown_master_row(db, constraint):
    assert rejects(db, ForeignKeyViolation, FOREIGN_KEYS[constraint]).constraint_name == constraint


@pytest.mark.parametrize("kind, tested", [("c", CHECKS), ("f", FOREIGN_KEYS)], ids=["check", "fkey"])
def test_every_constraint_has_a_negative_test(db, kind, tested):
    declared = rows(db, "SELECT conname FROM pg_constraint"
                        " WHERE contype = %s AND connamespace = 'public'::regnamespace", (kind,))
    assert {name for (name,) in declared} == set(tested)
