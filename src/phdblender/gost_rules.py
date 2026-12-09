"""SQLite rule profiles for dissertation and research-report GOST formats."""

GOST_PROFILES = {
    "gost-thesis": {
        "standard": "ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018",
        "rules": {
            "page_width_cm": "21",
            "page_height_cm": "29.7",
            "margin_left_cm": "3",
            "margin_right_cm": "1",
            "margin_top_cm": "2",
            "margin_bottom_cm": "2",
            "font_name": "Times New Roman",
            "font_size_pt": "14",
            "line_spacing": "1.5",
            "first_line_indent_cm": "1.25",
            "text_alignment": "JUSTIFY",
            "page_numbering": "Arabic numerals, continuous; title page included but unnumbered",
            "bibliography_standard": "ГОСТ Р 7.0.100-2018",
        },
    },
    "gost-report": {
        "standard": "ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018",
        "rules": {
            "page_width_cm": "21",
            "page_height_cm": "29.7",
            "margin_left_cm": "3",
            "margin_right_cm": "1",
            "margin_top_cm": "2",
            "margin_bottom_cm": "2",
            "font_name": "Times New Roman",
            "font_size_pt": "14",
            "line_spacing": "1.5",
            "first_line_indent_cm": "1.25",
            "text_alignment": "JUSTIFY",
            "page_numbering": "Arabic numerals, continuous; title page included but unnumbered",
            "bibliography_standard": "ГОСТ Р 7.0.100-2018",
        },
    },
}


def ensure_gost_rules(conn):
    """Insert or update GOST rule profiles without replacing user rules."""
    for profile, spec in GOST_PROFILES.items():
        conn.execute(
            "INSERT OR REPLACE INTO meta (profile, key, value) VALUES (?, ?, ?)",
            (profile, "standard", spec["standard"]),
        )
        conn.execute(
            "INSERT OR REPLACE INTO meta (profile, key, value) VALUES (?, ?, ?)",
            (profile, "description", "Базовый профиль форматирования; проверьте требования организации."),
        )
        for name, value in spec["rules"].items():
            conn.execute(
                "INSERT INTO rules (profile, category, name, value, description)"
                " VALUES (?, 'gost', ?, ?, ?)"
                " ON CONFLICT(profile, category, name) DO UPDATE SET"
                " value = excluded.value, description = excluded.description",
                (profile, name, value, spec["standard"]),
            )

    reference_types = (
        (
            "GOST 7.0.100-2018 — book",
            "Автор(ы). Заглавие : сведения, относящиеся к заглавию. — Издание. — "
            "Место издания : Издатель, год. — Объем.",
            "Иванов И. И. Научное исследование : учебное пособие. — Москва : Наука, 2024. — 200 с.",
        ),
        (
            "GOST 7.0.100-2018 — journal article",
            "Автор(ы). Заглавие статьи // Заглавие журнала. — Год. — Том, номер. — С. xx–yy.",
            "Иванов И. И. Методы исследования // Научный журнал. — 2024. — Т. 10, № 2. — С. 15–24.",
        ),
        (
            "GOST 7.0.100-2018 — electronic resource",
            "Автор(ы). Заглавие [Электронный ресурс]. — URL: адрес (дата обращения: ДД.ММ.ГГГГ).",
            "Иванов И. И. Материалы исследования [Электронный ресурс]. — URL: https://example.org (дата обращения: 01.01.2026).",
        ),
    )
    conn.executemany(
        "INSERT INTO reference_types (type_name, pattern, example) VALUES (?, ?, ?)"
        " ON CONFLICT(type_name) DO UPDATE SET pattern = excluded.pattern, example = excluded.example",
        reference_types,
    )
    conn.commit()
