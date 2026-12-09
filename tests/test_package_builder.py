import json

import pytest
from docx import Document

from phdblender.package_builder import generate_word_files, load_manifest
from phdblender.rules_db import init_db


def _write_manifest(tmp_path, documents=None):
    manifest = {
        "version": 1,
        "supervisor": {"id": "sup-1", "name": "Иванов Иван Иванович"},
        "candidate": {"id": "cand-1", "name": "Петров Петр Петрович"},
        "council": {
            "id": "council-1",
            "name": "Диссертационный совет",
            "members": [
                {"id": "member-1", "name": "Сидоров Сидор Сидорович", "role": "председатель"}
            ],
            "relations": [
                {
                    "from": "sup-1",
                    "to": "member-1",
                    "type": "COLLEAGUE_OF",
                    "description": "совместная работа",
                }
            ],
        },
        "documents": documents or [{"id": "chapter-1", "title": "Глава", "text": "# Введение\nТекст."}],
    }
    path = tmp_path / "package.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return path


def test_load_manifest_reads_markdown_and_rejects_path_escape(tmp_path):
    (tmp_path / "chapter.md").write_text("# Тема\nСодержание", encoding="utf-8")
    manifest_path = _write_manifest(
        tmp_path, [{"id": "chapter", "title": "Глава", "path": "chapter.md"}]
    )
    manifest = load_manifest(manifest_path)
    assert manifest["documents"][0]["text"] == "# Тема\nСодержание"

    outside = tmp_path.parent / "outside.md"
    outside.write_text("outside", encoding="utf-8")
    _write_manifest(tmp_path, [{"id": "chapter", "title": "Глава", "path": "../outside.md"}])
    with pytest.raises(ValueError, match="escapes"):
        load_manifest(manifest_path)


def test_generates_word_package_using_sqlite_gost_rules(tmp_path):
    manifest_path = _write_manifest(tmp_path)
    manifest = load_manifest(manifest_path)
    conn = init_db(tmp_path / "rules.sqlite")
    try:
        paths = generate_word_files(manifest, tmp_path / "out", conn, "gost-thesis")
        assert {path.name for path in paths} == {
            "supervisor.docx",
            "council.docx",
            "chapter-1.docx",
        }
        assert conn.execute(
            "SELECT value FROM rules WHERE profile = 'gost-thesis' AND name = 'font_size_pt'"
        ).fetchone()[0] == "14"
        supervisor = Document(tmp_path / "out" / "supervisor.docx")
        assert any("Иванов Иван Иванович" in paragraph.text for paragraph in supervisor.paragraphs)
        assert supervisor.styles["Normal"].font.size.pt == 14
        assert supervisor.styles["Heading 1"].font.name == "Times New Roman"
        council = Document(tmp_path / "out" / "council.docx")
        assert len(council.tables) == 1
        assert (tmp_path / "out" / "package-index.json").exists()
    finally:
        conn.close()


def test_rejects_unknown_relation_type(tmp_path):
    manifest_path = _write_manifest(tmp_path)
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["council"]["relations"][0]["type"] = "DYNAMIC_CYPHER"
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported"):
        load_manifest(manifest_path)


def test_rejects_duplicate_person_ids(tmp_path):
    manifest_path = _write_manifest(tmp_path)
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["candidate"]["id"] = data["supervisor"]["id"]
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate entity"):
        load_manifest(manifest_path)


def test_supervisor_can_also_be_a_council_member(tmp_path):
    manifest_path = _write_manifest(tmp_path)
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["council"]["members"].append(
        {"id": "sup-1", "name": "Иванов Иван Иванович", "role": "член совета"}
    )
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    manifest = load_manifest(manifest_path)
    assert manifest["council"]["members"][-1]["id"] == manifest["supervisor"]["id"]
