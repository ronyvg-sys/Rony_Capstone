
"""src/agents/tools/query_sql.py — SQL as a tool, safely.

Three safety rails:
  1. AUDIT LOGGING      — every query (allowed or denied) is logged.
  2. READ-ONLY DEFAULT  — only a single SELECT / WITH...SELECT is permitted.
  3. CONSTRAINED UPDATES — INSERT/UPDATE/DELETE/DROP and DDL are denied.

Runs against a local SQLite database, fully offline.
"""

from __future__ import annotations

import re
import sqlite3

from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field

from .base import Tool


# Resolve the database relative to Week14_Package.
DB_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "capstone_side.db"
)

# Statements that change data or schema — denied.
_FORBIDDEN = {
    "insert", "update", "delete", "drop", "alter", "create",
    "replace", "truncate", "attach", "detach", "pragma",
    "vacuum", "reindex", "grant", "revoke", "begin", "commit"
}

_MAX_ROWS = 50


def _strip_comments(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", " ", sql)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return sql.strip()


def is_read_only(sql: str) -> tuple[bool, str]:
    """Return (ok, reason). Only a single SELECT/WITH...SELECT is allowed."""

    clean = _strip_comments(sql)

    if not clean:
        return False, "empty query"

    statements = [
        s for s in clean.split(";") if s.strip()
    ]

    if len(statements) > 1:
        return False, "multiple statements are not allowed"

    first = statements[0].lstrip().split(None, 1)[0].lower()

    if first not in ("select", "with"):
        return False, (
            f"only SELECT queries are allowed (got '{first.upper()}')"
        )

    words = set(re.findall(r"[a-z_]+", clean.lower()))
    hit = words & _FORBIDDEN

    if hit:
        return False, (
            f"write/DDL keyword not permitted: {', '.join(sorted(hit))}"
        )

    return True, "ok"


class QuerySqlArgs(BaseModel):

    sql: str = Field(
        ...,
        description=(
            "A single read-only SQL SELECT query over the "
            "document_metadata table."
        )
    )

    purpose: str = Field(
        "",
        description=(
            "One phrase describing what the query is for "
            "(recorded in the audit log)."
        )
    )


class QuerySqlTool(Tool):

    name = "query_sql"

    description = (
        "Run a read-only SQL SELECT against the knowledge-base metadata "
        "database and return the rows. Use this for questions about the "
        "DOCUMENTS THEMSELVES — how many documents exist, which department "
        "owns them, their type, version, chunk_count, or when they were "
        "last updated. Table: document_metadata"
        "(id, source, title, doc_type, department, version, updated_at, "
        "chunk_count). Do NOT use it to answer questions about document "
        "CONTENTS — only their metadata."
    )

    Args = QuerySqlArgs

    idempotent = True
    has_side_effects = False

    def __init__(self, db_path: Path | str = DB_PATH):
        self.db_path = Path(db_path)

    def _audit(
        self,
        request: str,
        sql: str,
        decision: str,
        row_count: int | None,
        error: str | None
    ) -> None:

        con = sqlite3.connect(self.db_path)

        con.execute(
            "INSERT INTO audit_log "
            "(ts, actor, request, sql, decision, row_count, error) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                datetime.now(timezone.utc).isoformat(
                    timespec="seconds"
                ),
                "agent",
                request,
                sql,
                decision,
                row_count,
                error
            )
        )

        con.commit()
        con.close()

    def run(self, sql: str, purpose: str = "") -> str:

        ok, reason = is_read_only(sql)

        if not ok:
            self._audit(
                purpose, sql, "denied", None, reason
            )

            return (
                f"query_sql DENIED: {reason}. This tool is read-only; "
                f"write access is not available. "
                f"(Logged to the audit trail.)"
            )

        try:
            con = sqlite3.connect(self.db_path)

            cur = con.execute(sql)
            rows = cur.fetchmany(_MAX_ROWS)

            cols = (
                [d[0] for d in cur.description]
                if cur.description else []
            )

            con.close()

        except Exception as e:
            self._audit(
                purpose, sql, "error", None, str(e)
            )

            return f"query_sql error: {e}"

        self._audit(
            purpose, sql, "allowed", len(rows), None
        )

        if not rows:
            return "query_sql: (0 rows)"

        header = " | ".join(cols)

        body = "\n".join(
            " | ".join(str(v) for v in r)
            for r in rows
        )

        more = (
            ""
            if len(rows) < _MAX_ROWS
            else f"\n… (capped at {_MAX_ROWS} rows)"
        )

        return (
            f"{header}\n"
            f"{'-' * len(header)}\n"
            f"{body}{more}"
        )
