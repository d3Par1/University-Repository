"""Query helpers and the identifiers of the seed data (db/03_seed.sql)."""
import pytest

AUCTION, GREEDY = 1, 2              # experiments, 3 UAVs and 200 steps each
RUN_FINISHED = 1                    # auction, seed 1: finished, 5 of 5 targets
RUN_OPEN = 4                        # greedy, seed 2: still running, no events yet
UAV_OPEN = 10                       # the first UAV of RUN_OPEN

NEW_EVENT = ("INSERT INTO uav_event (uav_id, step, event_type, battery_level)"
             " VALUES (%s, %s, %s, %s)")


def rows(db, query, params=None):
    return db.execute(query, params).fetchall()


def scalar(db, query, params=None):
    return db.execute(query, params).fetchone()[0]


def rejects(db, error, query, params=None, match=None):
    """Runs a statement the database must refuse and returns the error details.

    Inside the transaction of the db fixture this block is a savepoint: it undoes the failed
    statement only, so the test can go on.
    """
    with pytest.raises(error, match=match) as caught:
        with db.transaction():
            db.execute(query, params)
    return caught.value.diag
