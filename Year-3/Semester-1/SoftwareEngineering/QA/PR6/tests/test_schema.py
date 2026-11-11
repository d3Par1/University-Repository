"""Structure of the database: tables, fields, keys and the master-detail chain."""
from decimal import Decimal

import pytest

from tests.helpers import AUCTION, rows, scalar

COLUMNS = {
    "experiment": [
        ("experiment_id", "integer", "NO"), ("name", "character varying", "NO"),
        ("strategy", "character varying", "NO"), ("uav_count", "smallint", "NO"),
        ("max_steps", "integer", "NO"), ("created_at", "timestamp with time zone", "NO"),
    ],
    "run": [
        ("run_id", "integer", "NO"), ("experiment_id", "integer", "NO"), ("seed", "integer", "NO"),
        ("status", "character varying", "NO"), ("steps", "integer", "NO"),
        ("targets_total", "smallint", "NO"), ("targets_found", "smallint", "NO"),
        ("started_at", "timestamp with time zone", "NO"),
        ("finished_at", "timestamp with time zone", "YES"),
    ],
    "uav": [
        ("uav_id", "integer", "NO"), ("run_id", "integer", "NO"), ("agent_no", "smallint", "NO"),
        ("battery_level", "numeric", "NO"), ("recharges", "smallint", "NO"),
        ("depleted", "boolean", "NO"),
    ],
    "uav_event": [
        ("event_id", "bigint", "NO"), ("uav_id", "integer", "NO"), ("step", "integer", "NO"),
        ("event_type", "character varying", "NO"), ("battery_level", "numeric", "YES"),
    ],
}


def test_database_contains_the_four_tables(db):
    tables = rows(db, "SELECT table_name FROM information_schema.tables"
                      " WHERE table_schema = 'public' ORDER BY table_name")
    assert [name for (name,) in tables] == list(COLUMNS)


@pytest.mark.parametrize("table", COLUMNS)
def test_fields_have_expected_types_and_nullability(db, table):
    actual = rows(db, "SELECT column_name, data_type, is_nullable FROM information_schema.columns"
                      " WHERE table_schema = 'public' AND table_name = %s"
                      " ORDER BY ordinal_position", (table,))
    assert actual == COLUMNS[table]


def test_every_table_has_a_single_column_primary_key(db):
    keys = rows(db, """
        SELECT tc.table_name, kcu.column_name
          FROM information_schema.table_constraints tc
          JOIN information_schema.key_column_usage kcu USING (constraint_schema, constraint_name)
         WHERE tc.table_schema = 'public' AND tc.constraint_type = 'PRIMARY KEY'
         ORDER BY tc.table_name""")
    assert keys == [("experiment", "experiment_id"), ("run", "run_id"), ("uav", "uav_id"),
                    ("uav_event", "event_id")]


def test_tables_form_the_master_detail_chain(db):
    # experiment <- run <- uav <- uav_event: three "master-detail" links in a row
    links = rows(db, """
        SELECT tc.table_name, ccu.table_name, rc.delete_rule
          FROM information_schema.table_constraints tc
          JOIN information_schema.referential_constraints rc
               USING (constraint_schema, constraint_name)
          JOIN information_schema.constraint_column_usage ccu
               USING (constraint_schema, constraint_name)
         WHERE tc.table_schema = 'public' AND tc.constraint_type = 'FOREIGN KEY'
         ORDER BY ccu.table_name""")
    assert links == [("run", "experiment", "RESTRICT"), ("uav", "run", "CASCADE"),
                     ("uav_event", "uav", "CASCADE")]


def test_functions_procedures_and_triggers_are_installed(db):
    routines = rows(db, "SELECT routine_name, routine_type FROM information_schema.routines"
                        " WHERE routine_schema = 'public' ORDER BY routine_name")
    assert routines == [
        ("finish_run", "PROCEDURE"), ("run_status_guard", "FUNCTION"),
        ("run_success_rate", "FUNCTION"), ("start_run", "PROCEDURE"),
        ("strategy_summary", "FUNCTION"), ("uav_event_apply", "FUNCTION"),
        ("uav_event_guard", "FUNCTION"), ("uav_limit", "FUNCTION"),
    ]
    triggers = rows(db, "SELECT trigger_name, event_object_table, action_timing, event_manipulation"
                        " FROM information_schema.triggers WHERE trigger_schema = 'public'"
                        " ORDER BY trigger_name")
    assert triggers == [
        ("run_status_guard", "run", "BEFORE", "UPDATE"),
        ("uav_event_apply", "uav_event", "AFTER", "INSERT"),
        ("uav_event_guard", "uav_event", "BEFORE", "INSERT"),
        ("uav_limit", "uav", "BEFORE", "INSERT"),
    ]


def test_new_rows_get_default_values(db):
    assert scalar(db, "INSERT INTO experiment (name, strategy, uav_count)"
                      " VALUES ('нова серія', 'auction', 1) RETURNING max_steps") == 1000
    run = rows(db, "INSERT INTO run (experiment_id, seed, targets_total) VALUES (%s, 99, 5)"
                   " RETURNING run_id, status, steps, targets_found, finished_at", (AUCTION,))
    assert run[0][1:] == ("running", 0, 0, None)
    uav = rows(db, "INSERT INTO uav (run_id, agent_no) VALUES (%s, 1)"
                   " RETURNING battery_level, recharges, depleted", (run[0][0],))
    assert uav == [(Decimal("100.00"), 0, False)]


def test_seed_data_is_loaded(db):
    counts = rows(db, "SELECT (SELECT count(*) FROM experiment), (SELECT count(*) FROM run),"
                      " (SELECT count(*) FROM uav), (SELECT count(*) FROM uav_event)")
    assert counts == [(2, 4, 12, 6)]
    assert rows(db, "SELECT run_id, experiment_id, seed, status FROM run ORDER BY run_id") == [
        (1, 1, 1, "finished"), (2, 1, 2, "finished"), (3, 2, 1, "finished"), (4, 2, 2, "running")]
