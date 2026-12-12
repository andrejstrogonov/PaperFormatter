"""Import dissertation package data and generate GOST-formatted Word files.

Валидация манифеста намеренно поднимает ``ValueError`` (смешанные ошибки
типа и значения), поэтому правило TRY004 отключено для этого файла.
"""

# ruff: noqa: TRY004

import json
import os
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from .gost_rules import GOST_PROFILE_NAMES
from .rules_db import get_flat_rules, get_meta, init_db

RELATION_TYPES = {
    "CHAIRS",
    "COLLEAGUE_OF",
    "COAUTHORED_WITH",
    "EXPERT_OF",
    "SECRETARY_OF",
    "RELATED_TO",
}
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
_MARKDOWN_RE = re.compile(r"(\*\*|__|\*|_|`)")


def load_manifest(manifest_path):
    """Load JSON data and referenced Markdown/text documents."""
    manifest_path = Path(manifest_path).resolve()
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read package manifest {manifest_path}: {exc}") from exc
    if not isinstance(manifest, dict) or manifest.get("version") != 1:
        raise ValueError("Manifest must be an object with version: 1")
    for key in ("supervisor", "council", "documents"):
        if key not in manifest:
            raise ValueError(f"Manifest is missing required field: {key}")

    supervisor = _record(manifest["supervisor"], "supervisor")
    council = _record(manifest["council"], "council")
    if not isinstance(council.get("members", []), list):
        raise ValueError("council.members must be a list")
    if not isinstance(council.get("relations", []), list):
        raise ValueError("council.relations must be a list")
    candidate = manifest.get("candidate")
    if candidate is not None:
        manifest["candidate"] = _record(candidate, "candidate")

    members = [_record(member, "council member") for member in council.get("members", [])]
    people_by_id = {supervisor["id"]: supervisor}
    if candidate:
        if candidate["id"] in people_by_id or candidate["id"] == council["id"]:
            raise ValueError(f"Duplicate entity id: {candidate['id']}")
        people_by_id[candidate["id"]] = candidate
    member_ids = set()
    for member in members:
        if member["id"] == council["id"] or member["id"] in member_ids:
            raise ValueError(f"Duplicate entity id: {member['id']}")
        member_ids.add(member["id"])
        existing = people_by_id.get(member["id"])
        if existing and existing["name"] != member["name"]:
            raise ValueError(f"Conflicting names for entity id: {member['id']}")
        people_by_id.setdefault(member["id"], member)
    people_ids = set(people_by_id)
    for relation in council.get("relations", []):
        if not isinstance(relation, dict):
            raise ValueError("Every council relation must be an object")
        source, target = relation.get("from"), relation.get("to")
        kind = str(relation.get("type", "RELATED_TO")).upper()
        if not isinstance(source, str) or not isinstance(target, str) \
                or source not in people_ids or target not in people_ids:
            raise ValueError(f"Relation endpoints must identify known people: {source!r}, {target!r}")
        if kind not in RELATION_TYPES:
            raise ValueError(f"Unsupported council relation type: {kind}")
        relation["type"] = kind
    council["members"] = members
    council["relations"] = council.get("relations", [])
    manifest["supervisor"] = supervisor
    manifest["council"] = council

    documents = manifest["documents"]
    if not isinstance(documents, list):
        raise ValueError("documents must be a list")
    seen_document_ids = set()
    root = manifest_path.parent
    loaded_documents = []
    for item in documents:
        if not isinstance(item, dict):
            raise ValueError("Every document must be an object")
        document = dict(item)
        document_id = _valid_id(document.get("id"), "document")
        if document_id in seen_document_ids:
            raise ValueError(f"Duplicate document id: {document_id}")
        seen_document_ids.add(document_id)
        document["id"] = document_id
        document["title"] = _required_text(document.get("title"), "document.title")
        if "text" in document:
            document["text"] = _required_text(document["text"], "document.text")
        elif "path" in document:
            source = (root / str(document["path"])).resolve()
            if root not in source.parents:
                raise ValueError(f"Document path escapes manifest directory: {document['path']}")
            if source.suffix.lower() not in {".md", ".txt"}:
                raise ValueError(f"Unsupported document format: {source.suffix}")
            try:
                document["text"] = source.read_text(encoding="utf-8-sig")
            except OSError as exc:
                raise ValueError(f"Cannot read document {source}: {exc}") from exc
            document["source"] = str(document["path"])
        else:
            raise ValueError(f"Document {document_id} must have text or path")
        loaded_documents.append(document)
    manifest["documents"] = loaded_documents
    return manifest


def _record(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    record = dict(value)
    record["id"] = _valid_id(record.get("id"), label)
    record["name"] = _required_text(record.get("name"), f"{label}.name")
    return record


def _valid_id(value, label):
    if not isinstance(value, str) or not _ID_RE.fullmatch(value):
        raise ValueError(f"{label}.id must match {_ID_RE.pattern}")
    return value


def _required_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def _neo4j_import(manifest, uri, username, password):
    try:
        from neo4j import GraphDatabase
    except ImportError as exc:
        raise RuntimeError("Neo4j driver is missing; install phdblender[databases]") from exc
    auth = (username, password) if username and password else None
    if bool(username) != bool(password):
        raise ValueError("Set both NEO4J_USERNAME and NEO4J_PASSWORD, or neither")
    with GraphDatabase.driver(uri, auth=auth) as driver:
        driver.verify_connectivity()
        driver.execute_query(
            "CREATE CONSTRAINT phdblender_person_id IF NOT EXISTS "
            "FOR (p:Person) REQUIRE p.id IS UNIQUE"
        )
        driver.execute_query(
            "CREATE CONSTRAINT phdblender_council_id IF NOT EXISTS "
            "FOR (c:DissertationCouncil) REQUIRE c.id IS UNIQUE"
        )
        people = {}

        def add_person(person, role):
            entry = people.setdefault(person["id"], {"person": person, "roles": set()})
            entry["roles"].add(role)
            for key, value in person.items():
                if value and not entry["person"].get(key):
                    entry["person"][key] = value

        add_person(manifest["supervisor"], "Supervisor")
        if manifest.get("candidate"):
            add_person(manifest["candidate"], "Candidate")
        for member in manifest["council"]["members"]:
            add_person(member, "CouncilMember")
        with driver.session() as session:
            for entry in people.values():
                person = entry["person"]
                props = {
                    "id": person["id"],
                    "name": person["name"],
                    "roles": sorted(entry["roles"]),
                    "description": person.get("description", ""),
                    "affiliation": person.get("affiliation", ""),
                    "degree": person.get("degree", ""),
                    "academic_title": person.get("academic_title", ""),
                    "research_interests": person.get("research_interests", []),
                    "council_role": person.get("role", ""),
                }
                session.run(
                    "MERGE (p:Person {id: $id}) SET p += $props",
                    id=person["id"],
                    props=props,
                ).consume()
                for role in entry["roles"]:
                    session.run(
                        "MATCH (p:Person {id: $id}) SET p:`" + role + "`",
                        id=person["id"],
                    ).consume()

            council = manifest["council"]
            session.run(
                "MERGE (c:DissertationCouncil {id: $id}) SET c += $props",
                id=council["id"],
                props={
                    "name": council["name"],
                    "organization": council.get("organization", ""),
                    "specialty": council.get("specialty", ""),
                    "description": council.get("description", ""),
                },
            ).consume()
            for member in council["members"]:
                session.run(
                    "MATCH (p:Person {id: $person_id}), (c:DissertationCouncil {id: $council_id}) "
                    "MERGE (p)-[:MEMBER_OF]->(c)",
                    person_id=member["id"],
                    council_id=council["id"],
                ).consume()
            if manifest.get("candidate"):
                session.run(
                    "MATCH (s:Person {id: $supervisor_id}), (c:Person {id: $candidate_id}) "
                    "MERGE (s)-[:SUPERVISES]->(c)",
                    supervisor_id=manifest["supervisor"]["id"],
                    candidate_id=manifest["candidate"]["id"],
                ).consume()
            for relation in council["relations"]:
                session.run(
                    f"MATCH (a:Person {{id: $source}}), (b:Person {{id: $target}}) "
                    f"MERGE (a)-[r:{relation['type']}]->(b) "
                    "SET r.description = $description",
                    source=relation["from"],
                    target=relation["to"],
                    description=relation.get("description", ""),
                ).consume()


def _mongo_import(manifest, uri, database_name):
    try:
        from pymongo import MongoClient
    except ImportError as exc:
        raise RuntimeError("MongoDB driver is missing; install phdblender[databases]") from exc
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        client.admin.command("ping")
        collection = client[database_name]["texts"]
        for document in manifest["documents"]:
            collection.replace_one(
                {"_id": document["id"]},
                {
                    "_id": document["id"],
                    "title": document["title"],
                    "text": document["text"],
                    "source": document.get("source", "manifest"),
                    "kind": document.get("kind", "text"),
                },
                upsert=True,
            )


def _add_page_number(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, instruction, separate, text, end):
        run._r.append(element)


def _new_document(rules, standard):
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(float(rules["page_width_cm"]))
    section.page_height = Cm(float(rules["page_height_cm"]))
    section.left_margin = Cm(float(rules["margin_left_cm"]))
    section.right_margin = Cm(float(rules["margin_right_cm"]))
    section.top_margin = Cm(float(rules["margin_top_cm"]))
    section.bottom_margin = Cm(float(rules["margin_bottom_cm"]))
    section.different_first_page_header_footer = True
    normal = doc.styles["Normal"]
    _set_style_font(normal, rules["font_name"], float(rules["font_size_pt"]), False)
    normal.paragraph_format.line_spacing = float(rules["line_spacing"])
    normal.paragraph_format.first_line_indent = Cm(float(rules["first_line_indent_cm"]))
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for name in ("Title", "Heading 1", "Heading 2", "Heading 3"):
        style = doc.styles[name]
        _set_style_font(style, rules["font_name"], float(rules["font_size_pt"]), True)
        style.paragraph_format.line_spacing = float(rules["line_spacing"])
        style.paragraph_format.first_line_indent = None
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_page_number(footer)
    doc.core_properties.comments = standard
    return doc


def _set_style_font(style, font_name, size_pt, bold):
    style.font.name = font_name
    style.font.size = Pt(size_pt)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attribute in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attribute), font_name)


def _add_markdown_text(doc, text):
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        heading = re.match(r"^(#{1,3})\s+(.+)$", stripped)
        if heading:
            doc.add_heading(_MARKDOWN_RE.sub("", heading.group(2)), level=len(heading.group(1)))
        elif re.match(r"^[-*]\s+", stripped):
            doc.add_paragraph(_MARKDOWN_RE.sub("", re.sub(r"^[-*]\s+", "", stripped)), style="List Bullet")
        elif re.match(r"^\d+[.)]\s+", stripped):
            doc.add_paragraph(_MARKDOWN_RE.sub("", re.sub(r"^\d+[.)]\s+", "", stripped)), style="List Number")
        else:
            doc.add_paragraph(_MARKDOWN_RE.sub("", stripped))


def generate_word_files(manifest, output_dir, conn, profile):
    """Generate separate supervisor, council and source-text DOCX files."""
    if profile not in GOST_PROFILE_NAMES:
        raise ValueError(f"Unknown GOST profile: {profile}")
    rules = get_flat_rules(conn, profile)
    standard = get_meta(conn, profile).get("standard")
    if not standard:
        raise ValueError(f"Missing GOST standard metadata for profile: {profile}")
    missing = {
        "page_width_cm", "page_height_cm", "margin_left_cm", "margin_right_cm",
        "margin_top_cm", "margin_bottom_cm", "font_name", "font_size_pt",
        "line_spacing", "first_line_indent_cm",
    } - rules.keys()
    if missing:
        raise ValueError(f"Incomplete SQLite rules for {profile}: {', '.join(sorted(missing))}")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = []

    supervisor = manifest["supervisor"]
    doc = _new_document(rules, standard)
    doc.add_heading("Научный руководитель", 0)
    doc.add_heading(supervisor["name"], 1)
    for field, caption in (
        ("degree", "Ученая степень"),
        ("academic_title", "Ученое звание"),
        ("affiliation", "Организация"),
        ("description", "Описание"),
    ):
        if supervisor.get(field):
            doc.add_paragraph(f"{caption}: {supervisor[field]}")
    if supervisor.get("research_interests"):
        doc.add_heading("Научные интересы", 2)
        for interest in supervisor["research_interests"]:
            doc.add_paragraph(str(interest), style="List Bullet")
    outputs.append(_save(doc, output_dir / "supervisor.docx"))

    council = manifest["council"]
    doc = _new_document(rules, standard)
    doc.add_heading(council["name"], 0)
    if council.get("organization"):
        doc.add_paragraph(f"Организация: {council['organization']}")
    if council.get("specialty"):
        doc.add_paragraph(f"Специальность: {council['specialty']}")
    if council.get("description"):
        doc.add_paragraph(council["description"])
    doc.add_heading("Состав совета", 1)
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    for cell, value in zip(table.rows[0].cells, ("ФИО", "Роль", "Организация")):
        cell.text = value
    all_people = [supervisor] + council["members"]
    if manifest.get("candidate"):
        all_people.append(manifest["candidate"])
    person_by_id = {person["id"]: person for person in all_people}
    for member in council["members"]:
        cells = table.add_row().cells
        cells[0].text = member["name"]
        cells[1].text = member.get("role", "член совета")
        cells[2].text = member.get("affiliation", "")
    if council["relations"]:
        doc.add_heading("Связи", 1)
        for relation in council["relations"]:
            source = person_by_id[relation["from"]]["name"]
            target = person_by_id[relation["to"]]["name"]
            detail = f" — {relation['description']}" if relation.get("description") else ""
            doc.add_paragraph(f"{source} — {relation['type']} → {target}{detail}", style="List Bullet")
    outputs.append(_save(doc, output_dir / "council.docx"))

    for source in manifest["documents"]:
        doc = _new_document(rules, standard)
        doc.add_heading(source["title"], 0)
        _add_markdown_text(doc, source["text"])
        outputs.append(_save(doc, output_dir / f"{source['id']}.docx"))

    index = {
        "standard": standard,
        "profile": profile,
        "documents": [path.name for path in outputs],
    }
    (output_dir / "package-index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return outputs


def _save(doc, path):
    doc.save(path)
    return path


def build_package(
    manifest_path,
    output_dir,
    db_path,
    profile,
    neo4j_uri=None,
    mongo_uri=None,
    neo4j_username=None,
    neo4j_password=None,
    mongo_database="phdblender",
    upload=True,
):
    """Load the manifest into the configured databases and write DOCX files."""
    manifest = load_manifest(manifest_path)
    if profile not in GOST_PROFILE_NAMES:
        raise ValueError(f"Unknown GOST profile: {profile}")
    if upload:
        _neo4j_import(
            manifest,
            neo4j_uri or os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
            neo4j_username if neo4j_username is not None else os.environ.get("NEO4J_USERNAME"),
            neo4j_password if neo4j_password is not None else os.environ.get("NEO4J_PASSWORD"),
        )
        _mongo_import(
            manifest,
            mongo_uri or os.environ.get("MONGODB_URI", "mongodb://localhost:27017"),
            mongo_database,
        )
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = init_db(db_path)
    try:
        return generate_word_files(manifest, output_dir, conn, profile)
    finally:
        conn.close()
