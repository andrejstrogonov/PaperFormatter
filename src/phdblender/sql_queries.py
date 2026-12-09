"""Load SQLite schema and named statements from packaged SQL files."""

from functools import lru_cache
from pathlib import Path

SQL_DIR = Path(__file__).with_name("sql")


@lru_cache(maxsize=1)
def named_queries():
    queries = {}
    current_name = None
    current_lines = []
    for line in (SQL_DIR / "queries.sql").read_text(encoding="utf-8").splitlines():
        if line.startswith("-- name: "):
            if current_name:
                queries[current_name] = "\n".join(current_lines).strip()
            current_name = line.removeprefix("-- name: ").strip()
            current_lines = []
        elif current_name:
            current_lines.append(line)
    if current_name:
        queries[current_name] = "\n".join(current_lines).strip()
    return queries


def statement(name):
    try:
        return named_queries()[name]
    except KeyError as exc:
        raise KeyError(f"Unknown SQLite query: {name}") from exc


def script(name):
    return (SQL_DIR / name).read_text(encoding="utf-8")
