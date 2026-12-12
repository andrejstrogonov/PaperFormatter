"""Tests for the CLI ``ai`` subcommands (offline, mocked model backend)."""
import pytest

from phdblender import llm
from phdblender.cli import build_parser, main

RESPONSE = {"choices": [{"message": {"content": "Переписанный текст абзаца."}}]}


@pytest.fixture()
def fake_backend(monkeypatch):
    calls = []

    def _post_json(url, headers, payload, timeout):
        calls.append(payload)
        content = payload["messages"][-1]["content"]
        if "Reply with the single word" in content:
            return {"choices": [{"message": {"content": " ok "}}]}
        return {"choices": [{"message": {"content": "ПЕРЕПИСАНО > " + content[:30]}}]}

    monkeypatch.setattr(llm, "_post_json", _post_json)
    monkeypatch.setenv("PHDBLENDER_LLM_BASE_URL", "http://fake.local/v1")
    monkeypatch.setenv("PHDBLENDER_LLM_MODEL", "fake-model")
    return calls


def _cache_file(tmp_path):
    return str(tmp_path / "llm_cache.json")


def test_ai_parser_subcommands():
    parser = build_parser()
    for argv in (
        ["ai", "ping"],
        ["ai", "settings"],
        ["ai", "rewrite", "in.md"],
        ["ai", "generate", "тема", "--parts", "skeleton,abstract"],
        ["ai", "cache", "--clear"],
    ):
        args = parser.parse_args(argv)
        assert args.command == "ai"
        assert callable(args.func)
    with pytest.raises(SystemExit):
        parser.parse_args(["ai"])


def test_ai_ping_ok(fake_backend, tmp_path, capsys):
    assert main(["ai", "ping", "--cache-file", _cache_file(tmp_path)]) == 0
    assert "fake-model" in capsys.readouterr().out


def test_ai_ping_failure(monkeypatch, tmp_path, capsys):
    def _boom(*_a, **_k):
        raise llm.LLMError("connection refused")

    monkeypatch.setattr(llm, "_post_json", _boom)
    monkeypatch.setenv("PHDBLENDER_LLM_BASE_URL", "http://bad.local/v1")
    assert main(["ai", "ping", "--cache-file", _cache_file(tmp_path)]) == 1
    assert "недоступно" in capsys.readouterr().err


def test_ai_rewrite_preserves_markdown(fake_backend, tmp_path):
    source = tmp_path / "draft.md"
    source.write_text(
        "# Статья\n\nДостаточно длинный абзац про нейросети и машинное "
        "обучение для проверки переписывания.\n\n![Рисунок 1](fig.png)\n",
        encoding="utf-8")
    out = tmp_path / "out.md"
    code = main(["ai", "rewrite", str(source), "-o", str(out),
                 "--cache-file", _cache_file(tmp_path)])
    assert code == 0
    text = out.read_text(encoding="utf-8")
    assert "# Статья" in text
    assert "![Рисунок 1](fig.png)" in text
    assert "ПЕРЕПИСАНО" in text


def test_ai_rewrite_cache_reuse(fake_backend, tmp_path):
    source = tmp_path / "draft.md"
    source.write_text(
        "Достаточно длинный абзац про языковые модели, который будет "
        "переписан дважды одним и тем же запросом.\n", encoding="utf-8")
    out1 = tmp_path / "out1.md"
    out2 = tmp_path / "out2.md"
    main(["ai", "rewrite", str(source), "-o", str(out1),
          "--cache-file", _cache_file(tmp_path)])
    n_calls_after_first = len(fake_backend)
    main(["ai", "rewrite", str(source), "-o", str(out2),
          "--cache-file", _cache_file(tmp_path)])
    assert len(fake_backend) == n_calls_after_first, \
        "повторное переписывание должно браться из кэша"
    assert out1.read_text(encoding="utf-8") == out2.read_text(encoding="utf-8")


def test_ai_generate_writes_parts(tmp_path, fake_backend):
    out = tmp_path / "gen.md"
    code = main(["ai", "generate", "Тема работы",
                 "--parts", "skeleton,abstract",
                 "-o", str(out), "--cache-file", _cache_file(tmp_path)])
    assert code == 0
    text = out.read_text(encoding="utf-8")
    assert "# Тема работы" in text
    assert "ПЕРЕПИСАНО" in text


def test_ai_cache_stats_and_clear(fake_backend, tmp_path, capsys):
    main(["ai", "generate", "Тема", "--parts", "skeleton",
          "--cache-file", _cache_file(tmp_path)])
    main(["ai", "cache", "--cache-file", _cache_file(tmp_path)])
    out = capsys.readouterr().out
    assert "Кэш ответов" in out
    assert '"backend": "json"' in out
    assert '"entries": 1' in out
    main(["ai", "cache", "--clear", "--cache-file", _cache_file(tmp_path)])
    out = capsys.readouterr().out
    assert "очищен" in out
