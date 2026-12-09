"""SQLite rule base for VAK article generation.

The base stores the rules recovered from the Word template
(data/VAKrules/TemplateFCSVSU.doc) and the target journal rules:
page geometry, fonts, paragraph styles, article structure and
bibliography patterns. Everything is editable with plain SQL.
"""
import sqlite3
import sys
from pathlib import Path

from . import seed_data as seed
from .gost_rules import ensure_gost_rules

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    profile TEXT NOT NULL,
    key     TEXT NOT NULL,
    value   TEXT NOT NULL,
    PRIMARY KEY (profile, key)
);

CREATE TABLE IF NOT EXISTS rules (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    profile     TEXT NOT NULL,
    category    TEXT NOT NULL,
    name        TEXT NOT NULL,
    value       TEXT NOT NULL,
    description TEXT,
    UNIQUE (profile, category, name)
);

CREATE TABLE IF NOT EXISTS styles (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    profile        TEXT NOT NULL,
    name           TEXT NOT NULL,
    purpose        TEXT,
    font           TEXT,
    size_pt        REAL,
    bold           INTEGER,
    italic         INTEGER,
    alignment      TEXT,
    first_line_cm  REAL,
    space_after_pt REAL,
    UNIQUE (profile, name)
);

CREATE TABLE IF NOT EXISTS sections (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    profile     TEXT NOT NULL,
    position    INTEGER NOT NULL,
    level       INTEGER,
    title       TEXT NOT NULL,
    kind        TEXT NOT NULL,
    numbered    INTEGER NOT NULL DEFAULT 0,
    prompt      TEXT,
    UNIQUE (profile, position)
);

CREATE TABLE IF NOT EXISTS reference_types (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    type_name TEXT UNIQUE,
    pattern  TEXT,
    example  TEXT
);
"""


def connect(db_path):
    """Open (and create if needed) the rule base."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path, force=False):
    """Create schema and load seed data. Returns the connection."""
    db_path = Path(db_path)
    if db_path.exists() and force:
        db_path.unlink()
    existed = db_path.exists()
    conn = connect(db_path)
    conn.executescript(SCHEMA)
    if not existed or not _has_data(conn):
        _load_seed(conn)
    ensure_gost_rules(conn)
    return conn


def _has_data(conn):
    cur = conn.execute("SELECT COUNT(*) FROM rules")
    return cur.fetchone()[0] > 0


def _load_seed(conn):
    for profile, kv in seed.META.items():
        for key, value in kv.items():
            conn.execute(
                "INSERT OR REPLACE INTO meta (profile, key, value) VALUES (?, ?, ?)",
                (profile, key, value),
            )
    for profile, rows in seed.RULES.items():
        for category, name, value, description in rows:
            conn.execute(
                "INSERT OR REPLACE INTO rules (profile, category, name, value, description)"
                " VALUES (?, ?, ?, ?, ?)",
                (profile, category, name, value, description),
            )
    for profile, rows in seed.STYLES.items():
        for name, purpose, font, size, bold, italic, align, indent, after in rows:
            conn.execute(
                "INSERT OR REPLACE INTO styles (profile, name, purpose, font, size_pt,"
                " bold, italic, alignment, first_line_cm, space_after_pt)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (profile, name, purpose, font, size, bold, italic, align, indent, after),
            )
    for profile in seed.PROFILES:
        for position, level, title, kind, numbered, prompt in seed.SECTIONS:
            conn.execute(
                "INSERT OR REPLACE INTO sections (profile, position, level, title, kind,"
                " numbered, prompt) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (profile, position, level, title, kind, numbered, prompt),
            )
    for type_name, pattern, example in seed.REFERENCE_TYPES:
        conn.execute(
            "INSERT OR REPLACE INTO reference_types (type_name, pattern, example)"
            " VALUES (?, ?, ?)",
            (type_name, pattern, example),
        )
    conn.commit()


def get_rules(conn, profile):
    """Return {category: {name: value}} for the profile."""
    out = {}
    for row in conn.execute("SELECT category, name, value FROM rules WHERE profile = ?", (profile,)):
        out.setdefault(row["category"], {})[row["name"]] = row["value"]
    return out


def get_flat_rules(conn, profile):
    """Return {name: value} ignoring categories."""
    return {row["name"]: row["value"] for row in conn.execute(
        "SELECT name, value FROM rules WHERE profile = ?", (profile,))}


def get_meta(conn, profile):
    return {row["key"]: row["value"] for row in conn.execute(
        "SELECT key, value FROM meta WHERE profile = ?", (profile,))}


def get_styles(conn, profile):
    """Return {style_name: spec-dict} ordered by id."""
    out = {}
    for row in conn.execute(
        "SELECT name, purpose, font, size_pt, bold, italic, alignment, first_line_cm,"
        " space_after_pt FROM styles WHERE profile = ? ORDER BY id", (profile,)
    ):
        out[row["name"]] = dict(row)
    return out


def get_sections(conn, profile):
    return [dict(row) for row in conn.execute(
        "SELECT position, level, title, kind, numbered, prompt FROM sections"
        " WHERE profile = ? ORDER BY position", (profile,))]


def get_reference_types(conn):
    return [dict(row) for row in conn.execute(
        "SELECT type_name, pattern, example FROM reference_types ORDER BY id")]


def set_rule(conn, profile, category, name, value, description=None):
    conn.execute(
        "INSERT INTO rules (profile, category, name, value, description)"
        " VALUES (?, ?, ?, ?, ?)"
        " ON CONFLICT(profile, category, name) DO UPDATE SET value = excluded.value,"
        " description = COALESCE(excluded.description, rules.description)",
        (profile, category, name, str(value), description),
    )
    conn.commit()


def profiles(conn):
    return [row["profile"] for row in conn.execute(
        "SELECT DISTINCT profile FROM rules ORDER BY profile")]


def main():
    """CLI entry: python -m phdblender.rules_db [db_path]"""
    db_path = sys.argv[1] if len(sys.argv) > 1 else "data/vak_rules.db"
    conn = init_db(db_path, force="--force" in sys.argv)
    print(f"Rule base: {db_path}")
    for profile in profiles(conn):
        n_rules = len(get_flat_rules(conn, profile))
        n_styles = len(get_styles(conn, profile))
        n_sections = len(get_sections(conn, profile))
        print(f"  {profile}: {n_rules} rules, {n_styles} styles, {n_sections} sections")
    conn.close()


if __name__ == "__main__":
    main()
