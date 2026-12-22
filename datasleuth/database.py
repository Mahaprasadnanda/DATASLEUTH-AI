"""Minimal SQLite persistence for investigation history and approval audit state."""
import json
import sqlite3
from pathlib import Path
from datasleuth.models import Incident


class IncidentStore:
    def __init__(self, path: str | Path = "datasleuth.db"):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True) if Path(self.path).parent != Path(".") else None
        self._initialise()

    def _connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialise(self):
        with self._connect() as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL,
                payload TEXT NOT NULL
            )""")

    def save(self, incident: Incident) -> None:
        payload = incident.model_dump_json()
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO incidents (incident_id, created_at, severity, status, payload) VALUES (?, ?, ?, ?, ?)",
                (incident.incident_id, incident.created_at.isoformat(), incident.severity.value, incident.status, payload),
            )

    def get(self, incident_id: str) -> Incident | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload FROM incidents WHERE incident_id = ?", (incident_id,)).fetchone()
        return Incident.model_validate_json(row["payload"]) if row else None

    def list(self, limit: int = 50) -> list[Incident]:
        with self._connect() as conn:
            rows = conn.execute("SELECT payload FROM incidents ORDER BY created_at DESC LIMIT ?", (max(1, min(limit, 200)),)).fetchall()
        return [Incident.model_validate_json(row["payload"]) for row in rows]

    def approve(self, incident_id: str, approver: str) -> Incident | None:
        incident = self.get(incident_id)
        if incident is None:
            return None
        incident.status = "approved"
        incident.approved_by = approver
        from datetime import datetime, timezone
        incident.approved_at = datetime.now(timezone.utc)
        self.save(incident)
        return incident
