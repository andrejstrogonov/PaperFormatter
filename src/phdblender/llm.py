"""Rewriting and generation of documents via any OpenAI-compatible API.

The client speaks the OpenAI ``/chat/completions`` wire format over plain
HTTP(S), so one implementation works with:

* hosted providers (OpenAI, Azure OpenAI-compatible endpoints, Groq, ...);
* local models run in **Docker** (Ollama, LocalAI, llama.cpp ``llama-server``,
  vLLM, LM Studio) that expose the OpenAI-compatible endpoint.

No third-party runtime dependency is required: the network calls use the
standard library. Responses are cached in a document store (see
:mod:`phdblender.docstore`): MongoDB when ``PHDBLENDER_MONGO_URI`` is set,
otherwise a local JSON file. Repeated requests (same endpoint, model and
prompt) are served instantly — that is the main source of speedup while
editing large documents.
"""
import hashlib
import json
import os
import re
import urllib.error
import urllib.request

__all__ = [
    "SYSTEM_ABSTRACT",
    "SYSTEM_REWRITE",
    "SYSTEM_SECTION",
    "SYSTEM_SKELETON",
    "LLMClient",
    "LLMError",
    "LLMSettings",
    "OpenAIClient",
    "cache_key",
    "rewrite_document",
    "settings_from_env",
]

DEFAULT_BASE_URL = "http://127.0.0.1:11434/v1"  # Ollama in Docker (port 11434)
DEFAULT_MODEL = "llama3.2"
DEFAULT_API_KEY = "ollama"

# System prompts tuned for Russian VAK articles.
SYSTEM_REWRITE = (
    "Ты — редактор научных статей для российских журналов из перечня ВАК. "
    "Перепиши текст академическим языком, сохранив все факты, цифры, формулы "
    "и научную строгость. Не добавляй фактов от себя. Следи за корректной "
    "терминологией, умеренной длиной абзацев, отсутствием разговорных "
    "оборотов и канцелярита, точностью в результатах и обозначениях. "
    "Верни только переписанный текст без пояснений и без изменения "
    "смысла исходника."
)
SYSTEM_SKELETON = (
    "Ты — помощник учёного. Составь скелет научной статьи для российского "
    "журнала ВАК по заданной теме в Markdown. Структура: УДК, название "
    "статьи, авторы, аннотация, ключевые слова на русском и английском, "
    "введение (актуальность и цель), обзор литературы, метод, результаты, "
    "обсуждение, заключение, список литературы. Верни только Markdown без "
    "пояснений."
)
SYSTEM_SECTION = (
    "Ты — автор научной статьи для журнала ВАК. Напиши указанный раздел "
    "статьи в научном стиле, со ссылками на источники в формате [N], "
    "с цифрами и конкретикой. Не выдумывай факты, о которых ничего не "
    "сказано. Верни только текст раздела в Markdown (подзаголовки уровнем "
    "### внутри раздела допустимы)."
)
SYSTEM_ABSTRACT = (
    "Ты — автор аннотации к научной статье. Составь аннотацию объёмом "
    "120–200 слов и 5–7 ключевых слов по тексту статьи. Верни строго в "
    "формате:\n"
    "**Аннотация.** текст\n"
    "**Ключевые слова:** слова\n\n"
    "**Abstract.** text\n"
    "**Keywords:** words"
)


class LLMError(RuntimeError):
    """Any failure while talking to the model endpoint."""


def settings_from_env(base_url=None, model=None, api_key=None, temperature=None,
                      max_tokens=None, timeout=None, cache_path=None):
    """Build an :class:`LLMSettings` from explicit args / environment."""
    return LLMSettings(
        base_url=base_url or os.getenv("PHDBLENDER_LLM_BASE_URL")
        or os.getenv("OPENAI_BASE_URL") or DEFAULT_BASE_URL,
        model=model or os.getenv("PHDBLENDER_LLM_MODEL")
        or os.getenv("OPENAI_MODEL_NAME") or DEFAULT_MODEL,
        api_key=api_key if api_key is not None else (
            os.getenv("PHDBLENDER_LLM_API_KEY")
            or os.getenv("OPENAI_API_KEY") or DEFAULT_API_KEY),
        temperature=float(temperature) if temperature is not None else float(
            os.getenv("PHDBLENDER_LLM_TEMPERATURE", "0.3")),
        max_tokens=int(max_tokens) if max_tokens is not None else int(
            os.getenv("PHDBLENDER_LLM_MAX_TOKENS", "2048")),
        timeout=float(timeout) if timeout is not None else float(
            os.getenv("PHDBLENDER_LLM_TIMEOUT", "120")),
        cache_path=cache_path,
    )


class LLMSettings:
    """Connection settings for an OpenAI-compatible endpoint."""

    def __init__(self, base_url, model, api_key, temperature=0.3,
                 max_tokens=2048, timeout=120.0, cache_path=None):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.cache_path = cache_path

    def public_dict(self):
        """Settings safe to print/log (the API key is masked)."""
        return {
            "base_url": self.base_url,
            "model": self.model,
            "api_key": (self.api_key[:3] + "…") if self.api_key else "",
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "timeout": self.timeout,
        }


def _post_json(url, headers, payload, timeout):
    """Low-level POST of a JSON body; returns the parsed JSON response."""
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise LLMError(f"HTTP {exc.code} from {url}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise LLMError(f"Cannot reach {url}: {exc.reason}") from exc
    except TimeoutError as exc:
        raise LLMError(f"Timeout after {timeout}s while calling {url}") from exc
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise LLMError(f"Non-JSON response from {url}: {raw[:200]!r}") from exc


def _extract_content(data):
    """Pull the assistant text out of a /chat/completions response."""
    if isinstance(data, dict) and data.get("error"):
        raise LLMError(f"Model error: {data['error']}")
    try:
        choice = data["choices"][0]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError(f"Unexpected response shape: {str(data)[:200]}") from exc
    message = choice.get("message") or dict(choice)
    content = message.get("content")
    if content is None:
        content = choice.get("text")
    if isinstance(content, list):  # some multimodal backends return parts
        content = "".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in content)
    if content is None:
        raise LLMError(f"No content in response: {str(data)[:200]}")
    return content.strip()


def cache_key(base_url, model, temperature, max_tokens, messages):
    """Deterministic key of a chat request (used by the response cache)."""
    canonical = json.dumps(
        [base_url, model, temperature, max_tokens, messages],
        ensure_ascii=True, sort_keys=True)
    return "chat:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class LLMClient:
    """OpenAI-compatible chat-completions client with optional caching.

    :param cache: any object with ``get(key) -> str|None``,
        ``set(key, value, meta=None)`` and ``stats()`` (see
        :func:`phdblender.docstore.get_cache`); ``None`` disables caching.
        ``use_cache=False`` in calls always bypasses it.
    """

    def __init__(self, settings=None, cache=None):
        self.settings = settings or settings_from_env()
        self.cache = cache

    # ------------------------------------------------------------------ HTTP

    def _completions_url(self):
        return f"{self.settings.base_url}/chat/completions"

    def _headers(self):
        headers = {"Content-Type": "application/json",
                   "Accept": "application/json"}
        if self.settings.api_key:
            headers["Authorization"] = f"Bearer {self.settings.api_key}"
        return headers

    def chat(self, messages, temperature=None, max_tokens=None, use_cache=True):
        """Send a chat request and return the assistant text."""
        temperature = self.settings.temperature if temperature is None \
            else float(temperature)
        max_tokens = self.settings.max_tokens if max_tokens is None \
            else int(max_tokens)
        key = cache_key(self.settings.base_url, self.settings.model,
                        temperature, max_tokens, messages)
        if use_cache and self.cache is not None:
            hit = self.cache.get(key)
            if hit is not None:
                return hit

        payload = {
            "model": self.settings.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        data = _post_json(
            self._completions_url(), self._headers(), payload,
            self.settings.timeout)
        text = _extract_content(data)
        if self.cache is not None:
            self.cache.set(key, text, meta={
                "model": self.settings.model,
                "base_url": self.settings.base_url,
                "temperature": temperature,
                "max_tokens": max_tokens,
            })
        return text

    def ping(self, timeout=None):
        """Return True when the endpoint answers a trivial request."""
        self.settings.timeout = timeout or self.settings.timeout
        try:
            reply = self.chat(
                [{"role": "user",
                  "content": "Reply with the single word: ok"}],
                temperature=0.0, max_tokens=8, use_cache=False)
        except LLMError:
            return False
        return bool(reply.strip().lower())

    # ------------------------------------------------------------- helpers

    def rewrite(self, text, instruction=None, use_cache=True,
                temperature=None):
        """Rewrite one text block in scientific style."""
        if instruction:
            user = f"Инструкция: {instruction}\n\nТекст для переписывания:\n{text}"
        else:
            user = f"Текст для переписывания:\n{text}"
        return self.chat(
            [{"role": "system", "content": SYSTEM_REWRITE},
             {"role": "user", "content": user}],
            temperature=temperature, use_cache=use_cache)

    def generate_abstract(self, title, topic=None, text=None, use_cache=True):
        """Abstract + keywords (RU and EN) for the given title."""
        user = f"Название статьи: {title}\n"
        if topic:
            user += f"Тема: {topic}\n"
        if text:
            user += f"Фрагмент текста статьи:\n{text[:12000]}\n"
        user += "Составь аннотацию и ключевые слова."
        return self.chat(
            [{"role": "system", "content": SYSTEM_ABSTRACT},
             {"role": "user", "content": user}],
            use_cache=use_cache)

    def generate_section(self, title, context=None, use_cache=True,
                         temperature=0.6):
        """Write a section of the article."""
        user = f"Раздел статьи: {title}\n"
        if context:
            user += f"\nКонтекст статьи:\n{context[:12000]}\n"
        user += "\nНапиши текст раздела."
        return self.chat(
            [{"role": "system", "content": SYSTEM_SECTION},
             {"role": "user", "content": user}],
            temperature=temperature, use_cache=use_cache)

    def generate_skeleton(self, topic, details="", use_cache=True):
        """Full article skeleton in Markdown for the given topic."""
        user = f"Тема статьи: {topic}\n"
        if details:
            user += f"Дополнительно: {details}\n"
        user += "Составь скелет статьи."
        return self.chat(
            [{"role": "system", "content": SYSTEM_SKELETON},
             {"role": "user", "content": user}],
            temperature=0.6, use_cache=use_cache)


# Backwards/forwards compatible name: the client is an OpenAI-compatible one.
OpenAIClient = LLMClient

_STRUCTURE_LINE_RE = re.compile(
    r"^(#{1,6}\s|!\[.*\]\(.*\)$|-{3,}\s*$|@?\|.*\|\s*$|\\\[|\\\(|"
    r">\s?\S|(\s*)([-*]|\d+[.)])\s|\*\*.*\*\*\s*$|\*\*[^*]{1,40}\*\*)")


def _chunk_text(text, max_chars=4000):
    """Split a long block into sentence-aligned chunks."""
    parts = re.split(r"(?<=[.!?…])\s+", text)
    chunks, current = [], ""
    for part in parts:
        if len(current) + len(part) + 1 <= max_chars:
            current = (current + " " + part).strip()
        else:
            if current:
                chunks.append(current)
            current = part
    if current:
        chunks.append(current)
    return chunks or [text]


# ------------------------------------------------------------------- documents

def rewrite_document(client, text, instruction=None, use_cache=True,
                     max_chars_per_block=4000):
    """Rewrite all plain paragraphs of a Markdown document.

    Structural elements — headings, figures, tables, formulas, lists,
    bibliography entries and bold captions — are kept untouched, so the
    document layout survives the rewrite.
    """
    blocks = text.split("\n\n")
    out = []
    for block in blocks:
        stripped = block.strip()
        if not stripped:
            out.append(block)
            continue
        structural = all(
            _STRUCTURE_LINE_RE.match(line) or not line.strip()
            for line in block.splitlines())
        if structural or len(stripped) < 40:
            out.append(block)
            continue
        chunks = _chunk_text(block, max_chars_per_block)
        rewritten = "\n\n".join(
            client.rewrite(chunk, instruction=instruction, use_cache=use_cache)
            for chunk in chunks)
        out.append(rewritten)
    return "\n\n".join(out)
