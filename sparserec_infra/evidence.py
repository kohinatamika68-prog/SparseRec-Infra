"""Trace, artifact integrity and local experiment-memory helpers."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class TraceRecorder:
    def __init__(self, path: Path, trace_id: str) -> None:
        self.path = path
        self.trace_id = trace_id
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("", encoding="utf-8")
        self._counter = 0

    def record(
        self,
        *,
        agent: str,
        skill: str,
        status: str,
        evidence: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        self._counter += 1
        row = {
            "trace_id": self.trace_id,
            "span_id": f"span-{self._counter:03d}",
            "timestamp": utc_now(),
            "agent": agent,
            "skill": skill,
            "status": status,
            "evidence": evidence,
            "details": details or {},
            "data_mode": "synthetic",
            "production_claim": False,
        }
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


class ExperimentStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS experiments (
                experiment_id TEXT PRIMARY KEY,
                updated_at TEXT NOT NULL,
                data_mode TEXT NOT NULL,
                scenario TEXT NOT NULL,
                input_sha256 TEXT NOT NULL,
                evaluation_json TEXT NOT NULL,
                decision_json TEXT NOT NULL,
                trace_path TEXT NOT NULL,
                production_claim INTEGER NOT NULL CHECK (production_claim = 0)
            )
            """
        )
        self.connection.commit()

    def record(
        self,
        *,
        experiment_id: str,
        scenario: str,
        input_sha256: str,
        evaluation: dict[str, Any],
        decision: dict[str, Any],
        trace_path: str,
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO experiments (
                experiment_id, updated_at, data_mode, scenario, input_sha256,
                evaluation_json, decision_json, trace_path, production_claim
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
            ON CONFLICT(experiment_id) DO UPDATE SET
                updated_at = excluded.updated_at,
                input_sha256 = excluded.input_sha256,
                evaluation_json = excluded.evaluation_json,
                decision_json = excluded.decision_json,
                trace_path = excluded.trace_path
            """,
            (
                experiment_id,
                utc_now(),
                "synthetic",
                scenario,
                input_sha256,
                json.dumps(evaluation, ensure_ascii=False, sort_keys=True),
                json.dumps(decision, ensure_ascii=False, sort_keys=True),
                trace_path,
            ),
        )
        self.connection.commit()

    def count(self, experiment_id: str) -> int:
        row = self.connection.execute(
            "SELECT COUNT(*) FROM experiments WHERE experiment_id = ?",
            (experiment_id,),
        ).fetchone()
        return int(row[0])

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "ExperimentStore":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
