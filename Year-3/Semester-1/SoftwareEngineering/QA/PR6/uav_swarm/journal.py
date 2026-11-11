"""Event journal in PostgreSQL — the real implementation of the EventLog interface.

EnergyManager reports its events through EventLog.record(); this adapter stores them in table
uav_event of the experiment results database (db/01_schema.sql).
"""
from __future__ import annotations

import psycopg


class PostgresEventLog:
    """Writes the events of one run; an agent is addressed by its number within the run."""

    def __init__(self, connection: psycopg.Connection, run_id: int) -> None:
        self.connection = connection
        self.run_id = run_id

    def record(self, event: str, **data: object) -> None:
        cursor = self.connection.execute(
            """
            INSERT INTO uav_event (uav_id, step, event_type, battery_level)
            SELECT uav_id, %(step)s::integer, %(event)s::varchar, %(level)s::numeric
              FROM uav
             WHERE run_id = %(run)s AND agent_no = %(agent)s
            """,
            {"run": self.run_id, "agent": data["agent"], "step": data["step"],
             "event": event, "level": data.get("level")},
        )
        if cursor.rowcount == 0:
            raise LookupError(f"agent {data['agent']} is not registered in run {self.run_id}")
