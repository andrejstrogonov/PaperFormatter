import pytest

from paperformatter import rules_db
from paperformatter.generator import generate_skeleton


@pytest.fixture()
def db(tmp_path):
    conn = rules_db.init_db(tmp_path / "rules.db")
    yield conn
    conn.close()


def test_skeleton_contains_all_sections(db):
    markdown = generate_skeleton(db, profile="template")
    structural = [s for s in rules_db.get_sections(db, "template")
                  if s["kind"] in ("section", "references")]
    for section in structural:
        assert section["title"] in markdown, section["title"]


def test_skeleton_has_gost_and_udk(db):
    markdown = generate_skeleton(db, profile="journal")
    assert "УДК" in markdown
    assert "ГОСТ Р 7.0.5-2008" in markdown
    assert "Аннотация" in markdown
    assert "Keywords" in markdown


def test_skeleton_with_author(db):
    markdown = generate_skeleton(db, profile="template",
                                 author="Иванов И. И.",
                                 title="ТЕСТОВАЯ СТАТЬЯ")
    assert "Иванов И. И." in markdown
    assert "ТЕСТОВАЯ СТАТЬЯ" in markdown
