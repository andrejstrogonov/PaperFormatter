-- name: enable_foreign_keys
PRAGMA foreign_keys = ON;

-- name: count_rules
SELECT COUNT(*) FROM rules;

-- name: insert_meta
INSERT OR REPLACE INTO meta (profile, key, value) VALUES (?, ?, ?);

-- name: insert_rule_seed
INSERT OR REPLACE INTO rules (profile, category, name, value, description)
VALUES (?, ?, ?, ?, ?);

-- name: insert_style_seed
INSERT OR REPLACE INTO styles (
    profile, name, purpose, font, size_pt, bold, italic, alignment,
    first_line_cm, space_after_pt
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);

-- name: insert_section_seed
INSERT OR REPLACE INTO sections (
    profile, position, level, title, kind, numbered, prompt
) VALUES (?, ?, ?, ?, ?, ?, ?);

-- name: insert_reference_seed
INSERT OR REPLACE INTO reference_types (type_name, pattern, example)
VALUES (?, ?, ?);

-- name: select_rules
SELECT category, name, value FROM rules WHERE profile = ?;

-- name: select_flat_rules
SELECT name, value FROM rules WHERE profile = ?;

-- name: select_meta
SELECT key, value FROM meta WHERE profile = ?;

-- name: select_styles
SELECT name, purpose, font, size_pt, bold, italic, alignment, first_line_cm,
       space_after_pt
FROM styles WHERE profile = ? ORDER BY id;

-- name: select_sections
SELECT position, level, title, kind, numbered, prompt
FROM sections WHERE profile = ? ORDER BY position;

-- name: select_reference_types
SELECT type_name, pattern, example FROM reference_types ORDER BY id;

-- name: upsert_rule
INSERT INTO rules (profile, category, name, value, description)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT(profile, category, name) DO UPDATE SET
    value = excluded.value,
    description = COALESCE(excluded.description, rules.description);

-- name: select_profiles
SELECT DISTINCT profile FROM rules ORDER BY profile;

-- name: select_rule_description
SELECT description FROM rules WHERE profile = ? AND category = ? AND name = ?;
