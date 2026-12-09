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
from .sql_queries import script, statement


def connect(db_path):
    """Open (and create if needed) the rule base."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute(statement("enable_foreign_keys"))
    return conn


def init_db(db_path, force=False):
    """Create schema and load seed data. Returns the connection."""
    db_path = Path(db_path)
    if db_path.exists() and force:
        db_path.unlink()
    existed = db_path.exists()
    conn = connect(db_path)
    conn.executescript(script("schema.sql"))
    if not existed or not _has_data(conn):
        _load_seed(conn)
    conn.executescript(script("gost_rules.sql"))
    return conn


def _has_data(conn):
    cur = conn.execute(statement("count_rules"))
    return cur.fetchone()[0] > 0


def _load_seed(conn):
    for profile, kv in seed.META.items():
        for key, value in kv.items():
            conn.execute(
                statement("insert_meta"),
                (profile, key, value),
            )
    for profile, rows in seed.RULES.items():
        for category, name, value, description in rows:
            conn.execute(
                statement("insert_rule_seed"),
                (profile, category, name, value, description),
            )
    for profile, rows in seed.STYLES.items():
        for name, purpose, font, size, bold, italic, align, indent, after in rows:
            conn.execute(
                statement("insert_style_seed"),
                (profile, name, purpose, font, size, bold, italic, align, indent, after),
            )
    for profile in seed.PROFILES:
        for position, level, title, kind, numbered, prompt in seed.SECTIONS:
            conn.execute(
                statement("insert_section_seed"),
                (profile, position, level, title, kind, numbered, prompt),
            )
    for type_name, pattern, example in seed.REFERENCE_TYPES:
        conn.execute(
            statement("insert_reference_seed"),
            (type_name, pattern, example),
        )
    conn.commit()


def get_rules(conn, profile):
    """Return {category: {name: value}} for the profile."""
    out = {}
    for row in conn.execute(statement("select_rules"), (profile,)):
        out.setdefault(row["category"], {})[row["name"]] = row["value"]
    return out


def get_flat_rules(conn, profile):
    """Return {name: value} ignoring categories."""
    return {row["name"]: row["value"] for row in conn.execute(
        statement("select_flat_rules"), (profile,))}


def get_meta(conn, profile):
    return {row["key"]: row["value"] for row in conn.execute(
        statement("select_meta"), (profile,))}


def get_styles(conn, profile):
    """Return {style_name: spec-dict} ordered by id."""
    out = {}
    for row in conn.execute(
        statement("select_styles"), (profile,)
    ):
        out[row["name"]] = dict(row)
    return out


def get_sections(conn, profile):
    return [dict(row) for row in conn.execute(
        statement("select_sections"), (profile,))]


def get_reference_types(conn):
    return [dict(row) for row in conn.execute(
        statement("select_reference_types"))]


def set_rule(conn, profile, category, name, value, description=None):
    conn.execute(
        statement("upsert_rule"),
        (profile, category, name, str(value), description),
    )
    conn.commit()


def profiles(conn):
    return [row["profile"] for row in conn.execute(
        statement("select_profiles"))]


def get_rule_description(conn, profile, category, name):
    row = conn.execute(
        statement("select_rule_description"), (profile, category, name)
    ).fetchone()
    return row["description"] if row and row["description"] else ""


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
