"""Document-store cache for LLM responses and generated texts.

Provides one ``get``/``set``/``clear``/``stats`` interface over two backends:

* **MongoDB** (document DB) — used automatically when ``PHDBLENDER_MONGO_URI``
  is set and ``pymongo`` is installed. It scales the cache across the network
  and is shared by all machines/agents working on the same project;
* **local JSON file** — always available, no server needed; serves as the
  default and keeps repeated LLM requests instant while editing.

Responses are cached by a deterministic content key (endpoint + model +
arguments + full prompt), so an identical request never hits the network
twice. This is the acceleration the UI and CLI use during PDF/DOCX
generation.
"""
import datetime
import json
import logging
import os
import threading
from pathlib import Path

logger = logging.getLogger(__name__)

MAX_ENTRIES = int(os.environ.get("PHDBLENDER_LLM_CACHE_SIZE", "2000"))
DEFAULT_CACHE_FILE = os.environ.get("PHDBLENDER_LLM_CACHE", "data/llm_cache.json")
DEFAULT_MONGO_URI = os.environ.get("PHDBLENDER_MONGO_URI")
DEFAULT_MONGO_DB = os.environ.get("PHDBLENDER_MONGO_DB", "phdblender")


class CacheStore:
    """Protocol: get(key) -> str|None, set(key, value, meta), clear(),
    stats() -> dict."""

    def get(self, key):
        raise NotImplementedError

    def set(self, key, value, meta=None):
        raise NotImplementedError

    def clear(self):
        raise NotImplementedError

    def stats(self):
        raise NotImplementedError


def _now():
    return datetime.datetime.now().isoformat(timespec="seconds")


class LocalJsonCache(CacheStore):
    """Thread-safe JSON-file cache with atomic writes and a size limit."""

    def __init__(self, path=DEFAULT_CACHE_FILE):
        self.path = Path(path)
        self._lock = threading.RLock()

    def _load(self):
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        return data if isinstance(data, list) else []

    def _save(self, entries):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    def get(self, key):
        with self._lock:
            for entry in self._load():
                if entry.get("key") == key:
                    return entry.get("value")
        return None

    def set(self, key, value, meta=None):
        with self._lock:
            entries = self._load()
            entries = [e for e in entries if e.get("key") != key]
            entries.insert(0, {
                "key": key,
                "value": value,
                "meta": meta or {},
                "created": _now(),
            })
            self._save(entries[:MAX_ENTRIES])

    def clear(self):
        with self._lock:
            if self.path.exists():
                self.path.unlink()

    def stats(self):
        with self._lock:
            entries = self._load()
        return {
            "backend": "json",
            "path": str(self.path),
            "entries": len(entries),
        }


class MongoCache(CacheStore):
    """Document DB (MongoDB) cache backend."""

    def __init__(self, uri=DEFAULT_MONGO_URI, database=DEFAULT_MONGO_DB,
                 collection="llm_cache"):
        try:
            from pymongo import MongoClient
        except ImportError as exc:  # pragma: no cover - guarded by get_cache()
            raise RuntimeError(
                "pymongo is missing; install `pip install phdblender[databases]`"
            ) from exc
        self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        self.client.admin.command("ping")
        self.collection = self.client[database][collection]

    def get(self, key):
        doc = self.collection.find_one({"_id": key}, {"value": 1})
        return doc["value"] if doc else None

    def set(self, key, value, meta=None):
        self.collection.replace_one(
            {"_id": key},
            {"_id": key, "value": value, "meta": meta or {},
             "created": _now()},
            upsert=True,
        )

    def clear(self):
        self.collection.delete_many({})

    def stats(self):
        return {"backend": "mongo", "uri": str(self.collection.database.client.HOST),
                "entries": self.collection.estimated_document_count()}


def get_cache(uri=None, path=None):
    """Return the best available cache backend.

    MongoDB wins when a URI is given or ``PHDBLENDER_MONGO_URI`` is set and
    ``pymongo`` is importable; otherwise a local JSON file is used.
    """
    uri = uri or DEFAULT_MONGO_URI
    if uri:
        try:
            return MongoCache(uri)
        except Exception as exc:  # noqa: BLE001 - любой сбой Mongo -> кэш на JSON
            logger.warning("MongoDB недоступна (%s); использую локальный JSON-кэш", exc)
    return LocalJsonCache(path or DEFAULT_CACHE_FILE)
