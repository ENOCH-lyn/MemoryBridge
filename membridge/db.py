"""SQLite storage for MemoryBridge.

Deliberately dependency-free: the service should run with a stock Python 3.11+
interpreter.  All timestamps are UTC ISO-8601 strings so that the same database
can be copied between machines without timezone surprises.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import sqlite3
import uuid
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 1


def utcnow() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:20]}"


def json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def json_loads(value: str | None, default: Any = None) -> Any:
    if value is None or value == "":
        return default
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


SCHEMA = r"""
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS identity (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    name            TEXT NOT NULL,
    persona         TEXT NOT NULL,
    style_json      TEXT NOT NULL DEFAULT '{}',
    boundaries_json TEXT NOT NULL DEFAULT '[]',
    version         INTEGER NOT NULL DEFAULT 1,
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    id               TEXT PRIMARY KEY,
    key              TEXT,
    name             TEXT NOT NULL,
    path             TEXT NOT NULL,
    conventions_json TEXT NOT NULL DEFAULT '[]',
    created_at       TEXT NOT NULL,
    updated_at       TEXT NOT NULL,
    deleted_at       TEXT
);
CREATE INDEX IF NOT EXISTS idx_projects_path ON projects(path);

CREATE TABLE IF NOT EXISTS directives (
    id          TEXT PRIMARY KEY,
    scope       TEXT NOT NULL CHECK (scope IN ('global', 'project')),
    project_id  TEXT REFERENCES projects(id) ON DELETE CASCADE,
    content     TEXT NOT NULL,
    priority    INTEGER NOT NULL DEFAULT 50,
    active      INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_directives_scope ON directives(scope, project_id, active);

CREATE TABLE IF NOT EXISTS memories (
    id          TEXT PRIMARY KEY,
    project_id  TEXT REFERENCES projects(id) ON DELETE CASCADE,
    type        TEXT NOT NULL DEFAULT 'fact',
    content     TEXT NOT NULL,
    confidence  REAL NOT NULL DEFAULT 0.8,
    source      TEXT NOT NULL DEFAULT 'manual',
    status      TEXT NOT NULL DEFAULT 'active',
    topic       TEXT,
    rationale   TEXT,
    conditions  TEXT,
    pinned      INTEGER NOT NULL DEFAULT 0,
    episode_id  TEXT,
    evidence_quote TEXT,
    content_hash TEXT,
    version     INTEGER NOT NULL DEFAULT 1,
    deleted_at  TEXT,
    uses        INTEGER NOT NULL DEFAULT 0,
    helpful     INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_memories_project ON memories(project_id, status);
CREATE INDEX IF NOT EXISTS idx_memories_type ON memories(type, status);

-- Every content/status change is snapshotted here before the row is updated,
-- so "what did this memory say last week" and revert are both answerable
-- without keeping duplicate rows in `memories`.
CREATE TABLE IF NOT EXISTS memory_revisions (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    memory_id      TEXT NOT NULL,
    version        INTEGER NOT NULL,
    type           TEXT,
    topic          TEXT,
    content        TEXT NOT NULL,
    confidence     REAL,
    importance     INTEGER,
    pinned         INTEGER,
    status         TEXT,
    rationale      TEXT,
    conditions     TEXT,
    source         TEXT,
    evidence_quote TEXT,
    valid_from     TEXT,
    valid_to       TEXT,
    changed_at     TEXT NOT NULL,
    changed_by     TEXT NOT NULL DEFAULT 'agent',
    reason         TEXT
);
CREATE INDEX IF NOT EXISTS idx_revisions_memory ON memory_revisions(memory_id, version);
CREATE INDEX IF NOT EXISTS idx_revisions_time ON memory_revisions(memory_id, changed_at);

CREATE TABLE IF NOT EXISTS episodes (
    id          TEXT PRIMARY KEY,
    project_id  TEXT REFERENCES projects(id) ON DELETE CASCADE,
    agent_id    TEXT NOT NULL DEFAULT 'agent_default',
    source      TEXT NOT NULL DEFAULT 'conversation',
    content     TEXT NOT NULL,
    meta_json   TEXT NOT NULL DEFAULT '{}',
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_episodes_project ON episodes(project_id, created_at);

CREATE TABLE IF NOT EXISTS documents (
    id          TEXT PRIMARY KEY,
    project_id  TEXT REFERENCES projects(id) ON DELETE CASCADE,
    path        TEXT NOT NULL,
    title       TEXT NOT NULL,
    content     TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_documents_project ON documents(project_id, path);

CREATE TABLE IF NOT EXISTS skills (
    id            TEXT PRIMARY KEY,
    project_id    TEXT REFERENCES projects(id) ON DELETE CASCADE,
    name          TEXT NOT NULL,
    slug          TEXT,
    trigger       TEXT NOT NULL,
    description   TEXT,
    steps_json    TEXT NOT NULL DEFAULT '[]',
    manifest_json TEXT NOT NULL DEFAULT '{}',
    dir_path      TEXT,
    file_count    INTEGER NOT NULL DEFAULT 0,
    status        TEXT NOT NULL DEFAULT 'candidate',
    success_count INTEGER NOT NULL DEFAULT 0,
    failure_count INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_skills_project ON skills(project_id, status);

CREATE TABLE IF NOT EXISTS sessions (
    context_version  TEXT PRIMARY KEY,
    agent_id         TEXT NOT NULL,
    project_id       TEXT,
    identity_version INTEGER NOT NULL,
    created_at       TEXT NOT NULL,
    expires_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vectors (
    owner_kind TEXT NOT NULL,
    owner_id   TEXT NOT NULL,
    model      TEXT NOT NULL,
    dim        INTEGER NOT NULL,
    vec        BLOB NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (owner_kind, owner_id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    at         TEXT NOT NULL,
    actor      TEXT NOT NULL DEFAULT 'system',
    action     TEXT NOT NULL,
    entity     TEXT,
    detail_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS users (
    id                   TEXT PRIMARY KEY,
    username             TEXT NOT NULL UNIQUE,
    password_hash        TEXT NOT NULL,
    role                 TEXT NOT NULL DEFAULT 'admin',
    must_change_password INTEGER NOT NULL DEFAULT 1,
    created_at           TEXT NOT NULL,
    updated_at           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS auth_sessions (
    id           TEXT PRIMARY KEY,
    user_id      TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at   TEXT NOT NULL,
    expires_at   TEXT NOT NULL,
    last_seen_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS api_tokens (
    id           TEXT PRIMARY KEY,
    user_id      TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    token_hash   TEXT NOT NULL UNIQUE,
    prefix       TEXT NOT NULL,
    created_at   TEXT NOT NULL,
    last_used_at TEXT,
    revoked_at   TEXT
);
"""


def connect(db_path: str | os.PathLike[str]) -> sqlite3.Connection:
    path = str(db_path)
    if path != ":memory:":
        Path(path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _init_fts(conn: sqlite3.Connection) -> None:
    """Create the FTS5 index when the SQLite build supports it.

    FTS5 ships with CPython's bundled SQLite on every platform we care about,
    but the service must still boot on stripped-down builds, so a failure here
    is non-fatal: retrieval falls back to vectors only.
    """
    try:
        conn.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS search_fts USING fts5("
            "owner_kind UNINDEXED, owner_id UNINDEXED, tokens, "
            "tokenize='unicode61 remove_diacritics 2')"
        )
    except sqlite3.OperationalError:
        pass


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    _init_fts(conn)
    # Lightweight migration for databases created before the stable project key.
    columns = {row[1] for row in conn.execute("PRAGMA table_info(projects)").fetchall()}
    if "key" not in columns:
        conn.execute("ALTER TABLE projects ADD COLUMN key TEXT")
    conn.execute("UPDATE projects SET key = 'name:' || lower(name) WHERE key IS NULL OR key = ''")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_projects_key ON projects(key)")
    project_columns = {row[1] for row in conn.execute("PRAGMA table_info(projects)").fetchall()}
    if "deleted_at" not in project_columns:
        conn.execute("ALTER TABLE projects ADD COLUMN deleted_at TEXT")
    memory_columns = {row[1] for row in conn.execute("PRAGMA table_info(memories)").fetchall()}
    for column, ddl in {
        "episode_id": "TEXT",
        "evidence_quote": "TEXT",
        "content_hash": "TEXT",
        "version": "INTEGER NOT NULL DEFAULT 1",
        "deleted_at": "TEXT",
    }.items():
        if column not in memory_columns:
            conn.execute(f"ALTER TABLE memories ADD COLUMN {column} {ddl}")
    memory_columns = {row[1] for row in conn.execute("PRAGMA table_info(memories)").fetchall()}
    for column in ("topic", "rationale", "conditions"):
        if column not in memory_columns:
            conn.execute(f"ALTER TABLE memories ADD COLUMN {column} TEXT")
    if "pinned" not in memory_columns:
        conn.execute("ALTER TABLE memories ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
    memory_columns = {row[1] for row in conn.execute("PRAGMA table_info(memories)").fetchall()}
    for column, ddl in {
        "importance": "INTEGER NOT NULL DEFAULT 3",
        "hits": "INTEGER NOT NULL DEFAULT 0",
        "last_hit_at": "TEXT",
        "archived_at": "TEXT",
        "archive_reason": "TEXT",
        "supersedes_id": "TEXT",
        "valid_from": "TEXT",
        "valid_to": "TEXT",
        "superseded_by": "TEXT",
    }.items():
        if column not in memory_columns:
            conn.execute(f"ALTER TABLE memories ADD COLUMN {column} {ddl}")
    conn.execute(
        "UPDATE memories SET valid_from = COALESCE(valid_from, created_at) WHERE valid_from IS NULL"
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_hash ON memories(content_hash, status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_topic ON memories(project_id, topic, status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_pinned ON memories(project_id, status, pinned)")
    skill_columns = {row[1] for row in conn.execute("PRAGMA table_info(skills)").fetchall()}
    for column, ddl in {
        "slug": "TEXT",
        "description": "TEXT",
        "manifest_json": "TEXT NOT NULL DEFAULT '{}'",
        "dir_path": "TEXT",
        "file_count": "INTEGER NOT NULL DEFAULT 0",
    }.items():
        if column not in skill_columns:
            conn.execute(f"ALTER TABLE skills ADD COLUMN {column} {ddl}")
    now = utcnow()
    conn.execute(
        """
        INSERT OR IGNORE INTO identity
            (id, name, persona, style_json, boundaries_json, version, updated_at)
        VALUES (1, ?, ?, ?, ?, 1, ?)
        """,
        (
            "默认",
            "可靠、直接、先给结论；不确定时明确说不确定。",
            json_dumps({"tone": "direct", "language": "zh"}),
            json_dumps(["不编造未经验证的事实", "不泄露密钥与隐私"]),
            now,
        ),
    )
    conn.execute(
        "INSERT OR IGNORE INTO meta(key, value) VALUES (?, ?)",
        ("schema_version", str(SCHEMA_VERSION)),
    )
    conn.commit()
