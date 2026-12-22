"""SQLite for local development and PostgreSQL for hosted persistence."""
from contextlib import contextmanager
import os
import sqlite3
from pathlib import Path
from typing import Iterator, Any

from datasleuth.models import Incident


class IncidentStore:
    def __init__(self, path: str | Path = "datasleuth.db"):
        self.path = str(path)
        self.database_url = os.getenv("DATABASE_URL", "").strip()
        self.use_postgres = self.database_url.startswith(("postgres://", "postgresql://"))

        if self.use_postgres:
            try:
                import psycopg  # noqa: F401
            except ImportError as exc:
                raise RuntimeError(
                    "DATABASE_URL is set to PostgreSQL, but psycopg is not installed. "
                    "Install the project requirements."
                ) from exc
            if self.database_url.startswith("postgres://"):
                self.database_url = "postgresql://" + self.database_url[len("postgres://"):]
        else:
            parent = Path(self.path).parent
            if str(parent) not in ("", "."):
                parent.mkdir(parents=True, exist_ok=True)

        self._initialise()

    @contextmanager
    def _connection(self) -> Iterator[Any]:
        if self.use_postgres:
            import psycopg
            from psycopg.rows import dict_row
            connection = psycopg.connect(
                self.database_url,
                row_factory=dict_row,
                prepare_threshold=None,
            )
        else:
            connection = sqlite3.connect(self.path)
            connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _execute(self, connection, statement: str, parameters=()):
        if self.use_postgres:
            statement = statement.replace("?", "%s")
        return connection.execute(statement, parameters)

    def _initialise(self):
        with self._connection() as conn:
            self._execute(conn, """CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL,
                payload TEXT NOT NULL
            )""")

    def save(self, incident: Incident) -> None:
        payload = incident.model_dump_json()
        with self._connection() as conn:
            self._execute(
                conn,
                "INSERT INTO incidents (incident_id, created_at, severity, status, payload) "
                "VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT (incident_id) DO UPDATE SET "
                "created_at = excluded.created_at, severity = excluded.severity, "
                "status = excluded.status, payload = excluded.payload",
                (
                    incident.incident_id,
                    incident.created_at.isoformat(),
                    incident.severity.value,
                    incident.status,
                    payload,
                ),
            )

    def get(self, incident_id: str) -> Incident | None:
        with self._connection() as conn:
            row = self._execute(
                conn, "SELECT payload FROM incidents WHERE incident_id = ?", (incident_id,)
            ).fetchone()
        return Incident.model_validate_json(row["payload"]) if row else None

    def list(self, limit: int = 50) -> list[Incident]:
        bounded_limit = max(1, min(limit, 200))
        with self._connection() as conn:
            rows = self._execute(
                conn,
                "SELECT payload FROM incidents ORDER BY created_at DESC LIMIT ?",
                (bounded_limit,),
            ).fetchall()
        return [Incident.model_validate_json(row["payload"]) for row in rows]

    def approve(self, incident_id: str, approver: str) -> Incident | None:
        incident = self.get(incident_id)
        if incident is None:
            return None
        from datetime import datetime, timezone
        incident.status = "approved"
        incident.approved_by = approver
        incident.approved_at = datetime.now(timezone.utc)
        self.save(incident)
        return incident
