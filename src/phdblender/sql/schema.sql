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
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    type_name TEXT UNIQUE,
    pattern   TEXT,
    example   TEXT
);
