from phdblender.ipdocs import (
    PATENT,
    SOFTWARE,
    generate_ip_documents,
    generate_patent_application,
    generate_software_registration,
    save_ip_documents,
)


def test_series_counts_match_request():
    docs = generate_ip_documents("Тема", software_count=3, patent_count=2)
    assert len(docs) == 5
    assert sum(1 for d in docs if d.kind == SOFTWARE) == 3
    assert sum(1 for d in docs if d.kind == PATENT) == 2


def test_series_documents_are_numbered_and_distinct():
    docs = generate_ip_documents("Тема", software_count=2, patent_count=2)
    indexes = [(d.kind, d.index) for d in docs]
    assert len(set(indexes)) == len(indexes)
    texts = [d.text for d in docs]
    assert len(set(texts)) == len(texts)
    assert "№1" in docs[0].title


def test_software_registration_content():
    doc = generate_software_registration("Анализ кода", index=1,
                                         author="Иванов И. И.")
    assert doc.kind == SOFTWARE
    assert "Программа для ЭВМ" in doc.text
    assert "Назначение программы" in doc.text
    assert "Иванов И. И." in doc.text
    assert "Анализ кода" in doc.text


def test_patent_application_content():
    doc = generate_patent_application("Анализ кода", index=2)
    assert doc.kind == PATENT
    assert "Формула изобретения" in doc.text
    assert "Уровень техники" in doc.text
    assert "2." in doc.text


def test_save_series_writes_files(tmp_path):
    docs = generate_ip_documents("Тема", software_count=1, patent_count=1)
    paths = save_ip_documents(docs, tmp_path)
    assert len(paths) == 2
    for path, doc in zip(paths, docs):
        assert path.exists()
        assert path.suffix == ".md"
        assert path.name.startswith(doc.kind)
        assert path.read_text(encoding="utf-8") == doc.text


def test_empty_request_returns_nothing():
    assert generate_ip_documents("Тема", software_count=0, patent_count=0) == []
