"""Tests for the document-store response cache (MongoDB or local JSON)."""
from phdblender.docstore import LocalJsonCache, get_cache


def test_local_json_cache_roundtrip(tmp_path):
    store = LocalJsonCache(str(tmp_path / "llm_cache.json"))
    assert store.get("missing") is None
    store.set("chat:abc", "ответ модели", meta={"model": "m"})
    assert store.get("chat:abc") == "ответ модели"
    store.set("chat:abc", "новый ответ", meta={"model": "m"})
    assert store.get("chat:abc") == "новый ответ"
    stats = store.stats()
    assert stats["backend"] == "json"
    assert stats["entries"] == 1


def test_local_json_cache_persists(tmp_path):
    path = str(tmp_path / "llm_cache.json")
    LocalJsonCache(path).set("k", "v")
    fresh = LocalJsonCache(path)
    assert fresh.get("k") == "v"


def test_local_json_cache_clear(tmp_path):
    store = LocalJsonCache(str(tmp_path / "llm_cache.json"))
    store.set("k", "v")
    store.clear()
    assert store.stats()["entries"] == 0
    assert store.get("k") is None


def test_get_cache_falls_back_to_json_without_mongo(tmp_path, monkeypatch):
    monkeypatch.delenv("PHDBLENDER_MONGO_URI", raising=False)
    cache = get_cache(path=str(tmp_path / "llm_cache.json"))
    assert isinstance(cache, LocalJsonCache)
    assert cache.stats()["entries"] == 0


def test_get_cache_falls_back_when_mongo_unreachable(tmp_path, monkeypatch):
    from phdblender import docstore

    def _unreachable(*_args, **_kwargs):
        raise RuntimeError("mongo unreachable")

    monkeypatch.setattr(docstore, "MongoCache", _unreachable)
    monkeypatch.setenv("PHDBLENDER_MONGO_URI", "mongodb://fake-host:27017")
    cache = get_cache(path=str(tmp_path / "llm_cache.json"))
    assert isinstance(cache, LocalJsonCache)
    assert cache.get("nope") is None
