"""Functions: success rate of a run and the summary table "auction vs greedy" (UAVS-30)."""
from decimal import Decimal

import pytest
from psycopg.errors import RaiseException

from tests.helpers import AUCTION, RUN_OPEN, rejects, rows, scalar

SUMMARY = "SELECT * FROM strategy_summary()"


@pytest.mark.parametrize("run_id, rate", [(1, "100.00"), (2, "80.00"), (3, "60.00"), (4, "0.00")])
def test_success_rate_of_the_seed_runs(db, run_id, rate):
    value = scalar(db, "SELECT run_success_rate(%s)", (run_id,))
    assert isinstance(value, Decimal)
    assert value == Decimal(rate)


def test_success_rate_is_rounded_to_two_digits(db):
    run_id = scalar(db, "INSERT INTO run (experiment_id, seed, targets_total, targets_found)"
                        " VALUES (%s, 50, 3, 1) RETURNING run_id", (AUCTION,))
    assert str(scalar(db, "SELECT run_success_rate(%s)", (run_id,))) == "33.33"


def test_success_rate_of_an_unknown_run_is_an_error(db):
    rejects(db, RaiseException, "SELECT run_success_rate(999)", match="run 999 not found")


def test_summary_compares_the_strategies(db):
    # auction: runs 1 and 2 (120 and 160 steps, 100 % and 80 %); greedy: run 3, UAV 7 depleted
    assert rows(db, SUMMARY) == [
        ("auction", 2, Decimal("140.0"), Decimal("90.00"), 0),
        ("greedy", 1, Decimal("180.0"), Decimal("60.00"), 1),
    ]


@pytest.mark.parametrize("status", ["running", "failed"])
def test_summary_counts_finished_runs_only(db, status):
    before = rows(db, SUMMARY)
    db.execute("UPDATE run SET steps = 50, targets_found = 5, status = %s WHERE run_id = %s",
               (status, RUN_OPEN))
    assert rows(db, SUMMARY) == before


def test_summary_includes_a_run_once_it_is_finished(db):
    db.execute("CALL finish_run(%s, 100, 5)", (RUN_OPEN,))
    assert rows(db, SUMMARY + " WHERE strategy = 'greedy'") == [
        ("greedy", 2, Decimal("140.0"), Decimal("80.00"), 1)]


def test_summary_is_empty_without_finished_runs(db):
    db.execute("DELETE FROM run WHERE status = 'finished'")
    assert rows(db, SUMMARY) == []
