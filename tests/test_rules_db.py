import pytest

from phdblender import rules_db


@pytest.fixture()
def db(tmp_path):
    conn = rules_db.init_db(tmp_path / "rules.db")
    yield conn
    conn.close()


def test_profiles_created(db):
    assert "template" in rules_db.profiles(db)
    assert "journal" in rules_db.profiles(db)


def test_page_rules_from_template(db):
    rules = rules_db.get_flat_rules(db, "template")
    assert rules["page_format"] == "A5"
    assert float(rules["margin_left_cm"]) == pytest.approx(2.0)
    assert float(rules["margin_right_cm"]) == pytest.approx(1.8)
    assert rules["font_name"] == "Times New Roman"
    assert float(rules["font_size_pt"]) == 14
    assert float(rules["figure_max_width_cm"]) == pytest.approx(11)


def test_journal_rules(db):
    rules = rules_db.get_flat_rules(db, "journal")
    assert rules["page_format"] == "A4"
    assert float(rules["margin_left_cm"]) == pytest.approx(3.0)
    assert float(rules["line_spacing"]) == pytest.approx(1.5)


def test_styles_present(db):
    styles = rules_db.get_styles(db, "template")
    assert "$_Статья_название" in styles
    assert "$_Абзац_(обычный)" in styles
    assert "$_Список_литературы" in styles
    assert styles["$_Листинг"]["font"] == "Courier New"


def test_sections_ordered(db):
    sections = rules_db.get_sections(db, "template")
    positions = [s["position"] for s in sections]
    assert positions == sorted(positions)
    kinds = {s["kind"] for s in sections}
    assert {"udk", "title", "abstract", "keywords", "section",
            "references"} <= kinds


def test_reference_types(db):
    types = {t["type_name"] for t in rules_db.get_reference_types(db)}
    assert "journal_article" in types
    assert "online_resource" in types


def test_gost_profiles_seed_rules_and_standard_metadata(db):
    thesis = rules_db.get_flat_rules(db, "gost-thesis")
    report = rules_db.get_flat_rules(db, "gost-report")
    assert thesis["margin_left_cm"] == "3"
    assert thesis["bibliography_standard"] == "ГОСТ Р 7.0.100-2018"
    assert report["font_size_pt"] == "14"
    assert rules_db.get_meta(db, "gost-thesis")["standard"] == (
        "ГОСТ Р 7.0.11-2011; ГОСТ Р 7.0.100-2018"
    )
    assert rules_db.get_meta(db, "gost-report")["standard"] == (
        "ГОСТ 7.32-2017; ГОСТ Р 7.0.100-2018"
    )


def test_set_rule_updates(db):
    rules_db.set_rule(db, "template", "font", "font_size_pt", 15)
    assert rules_db.get_flat_rules(db, "template")["font_size_pt"] == "15"


def test_init_is_idempotent(tmp_path):
    path = tmp_path / "rules.db"
    first = rules_db.init_db(path)
    first_count = len(rules_db.get_styles(first, "template"))
    first.close()
    conn = rules_db.init_db(path)  # second open must not duplicate
    assert len(rules_db.get_styles(conn, "template")) == first_count
    assert "gost-thesis" in rules_db.profiles(conn)
    conn.close()
