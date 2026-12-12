"""Tests for the OpenAI-compatible LLM client and document rewriting."""
import pytest

from phdblender import llm
from phdblender.docstore import LocalJsonCache
from phdblender.llm import (
    LLMClient,
    LLMSettings,
    _extract_content,
    cache_key,
    rewrite_document,
)

SAMPLE_RESPONSE = {"choices": [{"message": {"content": "Новый текст абзаца."}}]}
DOC = """# НАЗВАНИЕ СТАТЬИ

Актуальность связана с языковыми моделями и машинным обучением; в работе
предложена новая архитектура и проведён эксперимент на открытом корпусе.

**УДК:** `004.42`

**Аннотация.** Краткое описание содержания статьи и полученных выводов.

![Рисунок 1](../figures/fig1.png)

| Метрика | Значение |
|---|---|
| CC | 12 |

## Список литературы

1. Иванов И. Текст // Журнал. 2024.
"""


def make_client(tmp_path, **kwargs):
    settings = LLMSettings(
        base_url=kwargs.get("base_url", "http://test.local/v1"),
        model=kwargs.get("model", "test-model"),
        api_key="secret",
        temperature=0.3,
        max_tokens=128,
    )
    return LLMClient(settings, cache=kwargs.get("cache"))


def test_extract_content_standard():
    assert _extract_content(SAMPLE_RESPONSE) == "Новый текст абзаца."


def test_extract_content_error():
    with pytest.raises(llm.LLMError):
        _extract_content({"error": {"message": "out of tokens"}})


def test_extract_content_malformed():
    with pytest.raises(llm.LLMError):
        _extract_content({"foo": 1})


def test_cache_key_deterministic():
    messages = [{"role": "user", "content": "hi"}]
    a = cache_key("u", "m", 0.3, 128, messages)
    b = cache_key("u", "m", 0.3, 128, messages)
    assert a == b
    assert a != cache_key("u2", "m", 0.3, 128, messages)


def test_chat_posts_and_returns(monkeypatch):
    captured = {}

    def fake_post_json(url, headers, payload, timeout):
        captured.update(url=url, headers=headers, payload=payload)
        return SAMPLE_RESPONSE

    monkeypatch.setattr(llm, "_post_json", fake_post_json)
    client = make_client(None)
    answer = client.chat([{"role": "user", "content": "напиши"}])
    assert answer == "Новый текст абзаца."
    assert captured["url"].endswith("/chat/completions")
    assert captured["payload"]["model"] == "test-model"
    assert captured["headers"]["Authorization"] == "Bearer secret"


def test_chat_uses_cache(monkeypatch, tmp_path):
    cache = LocalJsonCache(str(tmp_path / "c.json"))
    calls = []

    def fake_post_json(url, headers, payload, timeout):
        calls.append(payload)
        return SAMPLE_RESPONSE

    monkeypatch.setattr(llm, "_post_json", fake_post_json)
    client = make_client(None, cache=cache)
    client.chat([{"role": "user", "content": "раз"}])
    client.chat([{"role": "user", "content": "раз"}])
    assert len(calls) == 1, "второй запрос должен прийти из кэша"

    # без кэша трогаем сеть снова
    client.cache = None
    client.chat([{"role": "user", "content": "раз"}], use_cache=False)
    assert len(calls) == 2


def test_rewrite_document_preserves_structure(monkeypatch):
    calls = []

    def fake_post_json(url, headers, payload, timeout):
        calls.append(payload)
        return {"choices": [{"message": {"content": "ПЕРЕПИСАНО: " +
                                         payload["messages"][-1]["content"][:20]}}]}

    monkeypatch.setattr(llm, "_post_json", fake_post_json)
    client = make_client(None)
    out = rewrite_document(client, DOC)
    assert "# НАЗВАНИЕ СТАТЬИ" in out
    assert "![Рисунок 1](../figures/fig1.png)" in out
    assert "| Метрика |" in out
    assert "1. Иванов И. Текст // Журнал. 2024." in out
    assert "**УДК:** `004.42`" in out
    assert "**Аннотация.**" in out
    assert "ПЕРЕПИСАНО" in out
    assert "предложена новая архитектура" not in out
    assert len(calls) >= 1


def test_docstring_helpers_use_cache(monkeypatch, tmp_path):
    cache = LocalJsonCache(str(tmp_path / "c.json"))
    calls = []

    def fake_post_json(url, headers, payload, timeout):
        calls.append(1)
        return {"choices": [{"message": {"content": "ответ"}}]}

    monkeypatch.setattr(llm, "_post_json", fake_post_json)
    client = make_client(None, cache=cache)
    client.generate_skeleton("Тема статьи")
    client.generate_abstract("Название")
    client.generate_section("Методика")
    client.rewrite("Текст для переписывания, достаточно длинный абзац.")
    # повторные запросы — из кэша
    client.generate_skeleton("Тема статьи")
    assert len(calls) == 4
    assert cache.stats()["entries"] >= 4


def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("PHDBLENDER_LLM_BASE_URL", "http://env/v1")
    monkeypatch.setenv("PHDBLENDER_LLM_MODEL", "env-model")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    settings = llm.settings_from_env(base_url="http://explicit/v1")
    assert settings.base_url == "http://explicit/v1"  # явный аргумент важнее env
    settings = llm.settings_from_env()
    assert settings.base_url == "http://env/v1"
    assert settings.model == "env-model"
