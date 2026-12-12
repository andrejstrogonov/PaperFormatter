INSERT OR REPLACE INTO meta (profile, key, value) VALUES
    ('gost-thesis', 'standard', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'description', 'Базовый профиль форматирования; проверьте требования организации.'),
    ('gost-report', 'standard', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'description', 'Базовый профиль форматирования; проверьте требования организации.');

INSERT OR IGNORE INTO rules (profile, category, name, value, description) VALUES
    ('gost-thesis', 'gost', 'page_width_cm', '21', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'page_height_cm', '29.7', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'margin_left_cm', '3', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'margin_right_cm', '1', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'margin_top_cm', '2', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'margin_bottom_cm', '2', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'font_name', 'Times New Roman', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'font_size_pt', '14', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'line_spacing', '1.5', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'first_line_indent_cm', '1.25', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'text_alignment', 'JUSTIFY', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'page_numbering', 'Arabic numerals, continuous; title page included but unnumbered', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-thesis', 'gost', 'bibliography_standard', 'ГОСТ Р 7.0.100-2018', 'ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'page_width_cm', '21', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'page_height_cm', '29.7', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'margin_left_cm', '3', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'margin_right_cm', '1', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'margin_top_cm', '2', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'margin_bottom_cm', '2', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'font_name', 'Times New Roman', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'font_size_pt', '14', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'line_spacing', '1.5', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'first_line_indent_cm', '1.25', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'text_alignment', 'JUSTIFY', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'page_numbering', 'Arabic numerals, continuous; title page included but unnumbered', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018'),
    ('gost-report', 'gost', 'bibliography_standard', 'ГОСТ Р 7.0.100-2018', 'ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018')
ON CONFLICT(profile, category, name) DO UPDATE SET
    value = excluded.value,
    description = excluded.description;

INSERT OR IGNORE INTO reference_types (type_name, pattern, example) VALUES
    ('GOST 7.0.100-2018 — book',
     'Автор(ы). Заглавие : сведения, относящиеся к заглавию. — Издание. — Место издания : Издатель, год. — Объем.',
     'Иванов И. И. Научное исследование : учебное пособие. — Москва : Наука, 2024. — 200 с.'),
    ('GOST 7.0.100-2018 — journal article',
     'Автор(ы). Заглавие статьи // Заглавие журнала. — Год. — Том, номер. — С. xx–yy.',
     'Иванов И. И. Методы исследования // Научный журнал. — 2024. — Т. 10, № 2. — С. 15–24.'),
    ('GOST 7.0.100-2018 — electronic resource',
     'Автор(ы). Заглавие [Электронный ресурс]. — URL: адрес (дата обращения: ДД.ММ.ГГГГ).',
     'Иванов И. И. Материалы исследования [Электронный ресурс]. — URL: https://example.org (дата обращения: 01.01.2026).')
ON CONFLICT(type_name) DO UPDATE SET
    pattern = excluded.pattern,
    example = excluded.example;
