"""Estimates of article quality for the UI panel.

Three transparent heuristics over the Markdown draft:

* ``relevance``  - recency and quality of sources, topical terms, stated
  актуальность in the introduction (0..100, higher is better);
* ``novelty``    - novelty markers, own experiment, artifacts, numbers of
  results (0..100, higher is better);
* ``borrowing``  - internal 5-gram repetition, scientific cliche density and
  (optional) overlap with a local corpus of other papers (0..100 %,
  lower is better).

The estimates are reproducible local heuristics, not a substitute for
Антиплагиат or peer review; the report states this explicitly.
"""
import datetime
import re

# Markers of novelty claims (word stems matched on lowercase text).
NOVELTY_MARKERS = (
    "впервые", "научная новизна", "новизн", "предложен", "разработан",
    "оригинальн", "в отличие от", "уникальн", "расширен", "улучшен",
    "новый подход", "новая архитектура", "модифицирован",
)

# Stems of topical terms that raise relevance.
RELEVANCE_TERMS = (
    "языков", "llm", "нейросет", "нейрон", "машинн", "искусственн",
    "мутацион", "трансформер", "больших", "обучени", "автоматиз",
    "качество программ",
)

# Ready-made scientific cliches: cheap padding, easy to borrow.
CLICHES = (
    "актуальность темы", "актуальность работы обусловлена",
    "на протяжении последних лет", "в настоящее время", "в последнее время",
    "в данной статье рассматривается", "в данной работе рассматривается",
    "необходимо отметить", "следует отметить, что", "как известно",
    "на сегодняшний день", "в современном мире", "широкое распространение",
    "научно-технический прогресс", "в заключение следует отметить",
    "играет важную роль", "приобретает особое значение",
)

_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
_WORD_RE = re.compile(r"[a-zа-яё0-9]+", re.IGNORECASE)
_NUMBER_RE = re.compile(r"\b\d+(?:[.,]\d+)?\b")
_REF_SECTION_RE = re.compile(
    r"(?im)^\s*#{1,3}\s*(список\s+литературы|references)\s*$")


def _words(text):
    return _WORD_RE.findall(text.lower())


def _reference_section(md_text):
    """Return the text of the bibliography section (may be empty)."""
    match = _REF_SECTION_RE.search(md_text)
    if not match:
        return ""
    rest = md_text[match.end():]
    nxt = re.search(r"(?m)^\s*#{1,3}\s", rest)
    return rest[:nxt.start()] if nxt else rest


def _body_without_references(md_text):
    return _REF_SECTION_RE.sub(lambda m: "\n" * m.group(0).count("\n"), md_text)


def reference_entries(md_text):
    """Numbered reference lines of the bibliography section."""
    section = _reference_section(md_text)
    return [line.strip() for line in section.splitlines()
            if re.match(r"^\d+[.)]\s", line.strip())]


def reference_years(md_text):
    section = _reference_section(md_text)
    return sorted({int(m.group()) for m in _YEAR_RE.finditer(section)})


# ---------------------------------------------------------------- metrics

def _relevance(md_text, now_year):
    details = []
    score = 0.0

    years = reference_years(md_text)
    if years:
        recent = [y for y in years if y >= now_year - 5]
        share = len(recent) / len(years)
        score += 30 * share
        details.append(f"источники не старше 5 лет: {len(recent)} из {len(years)}"
                       f" (+{30 * share:.0f})")
        if any(y >= now_year - 1 for y in years):
            score += 15
            details.append("есть источники последних двух лет (+15)")
        if any(y >= now_year for y in years):
            score += 5
            details.append("есть источники текущего года (+5)")
    else:
        details.append("годы в списке литературы не найдены (+0)")

    entries = reference_entries(md_text)
    score += min(15, 3 * len(entries))
    details.append(f"источников в списке: {len(entries)}"
                   f" (+{min(15, 3 * len(entries)):.0f})")

    if entries:
        with_doi = sum(1 for e in entries if "doi" in e.lower())
        if with_doi >= max(1, len(entries) // 2):
            score += 10
            details.append(f"DOI у {with_doi} из {len(entries)} источников (+10)")

    lower = md_text.lower()
    hits = sorted({t for t in RELEVANCE_TERMS if t in lower})
    terms_score = 20 * min(1.0, len(hits) / 6)
    score += terms_score
    details.append(f"термины актуальной тематики: {len(hits)}"
                   f" (+{terms_score:.0f})")

    intro = lower.split("##", 1)[-1][:2000]
    if "актуальн" in intro or "современн" in intro:
        score += 10
        details.append("актуальность заявлена во введении (+10)")

    return min(100, round(score)), details


def _novelty(md_text):
    details = []
    score = 0.0
    lower = md_text.lower()

    markers = sorted({m for m in NOVELTY_MARKERS if m in lower})
    markers_score = min(30, 6 * len(markers))
    score += markers_score
    details.append(f"маркеры новизны: {len(markers)} из {len(NOVELTY_MARKERS)}"
                   f" (+{markers_score})")

    if re.search(r"(?im)^#{1,3}\s*[^#\n]*(эксперимент|результат)", md_text):
        score += 20
        details.append("есть раздел с экспериментом/результатами (+20)")
    if "ограничен" in lower:
        score += 15
        details.append("явно описаны ограничения (+15)")
    if re.search(r"(?im)^#{1,3}\s*[^#\n]*(обсуждени|discussion)", md_text):
        score += 5
        details.append("есть обсуждение результатов (+5)")
    if re.search(r"(?im)^#{1,3}\s*[^#\n]*(заключени|conclusion)", md_text):
        score += 5
        details.append("есть заключение (+5)")

    artifacts = (len(re.findall(r"^!\[", md_text, re.MULTILINE))
                 + len(re.findall(r"(?m)^\|", md_text))
                 + len(re.findall(r"\\\[", md_text)))
    artifacts_score = min(15, 3 * min(artifacts, 5))
    score += artifacts_score
    details.append(f"артефакты (рисунки/таблицы/формулы): {artifacts}"
                   f" (+{artifacts_score})")

    body = _body_without_references(md_text)
    numbers = {n for n in _NUMBER_RE.findall(body) if not _YEAR_RE.fullmatch(n)}
    numbers_score = min(10, len(numbers))
    score += numbers_score
    details.append(f"собственные числовые результаты: {len(numbers)}"
                   f" (+{numbers_score})")

    if re.search(r"(показал[аи]?|составил[аи]?|получен[аи]?|выявлен)", lower):
        score += 10
        details.append("в тексте сформулированы полученные результаты (+10)")

    return min(100, round(score)), details


def _shingles(words, size):
    return {tuple(words[i:i + size]) for i in range(max(0, len(words) - size + 1))}


def _jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _borrowing(md_text, corpus_texts=None):
    details = []
    words = _words(md_text)
    if len(words) < 20:
        return 0, ["слишком короткий текст для оценки (+0)"]

    grams = []
    for i in range(len(words) - 4):
        grams.append(tuple(words[i:i + 5]))
    repeated = len(grams) - len(set(grams))
    internal = repeated / len(grams)
    details.append(f"внутренние повторы 5-грамм: {internal:.1%}"
                   f" ({repeated} из {len(grams)})")

    lower = " ".join(words)
    cliche_hits = sum(1 for c in CLICHES if " ".join(_words(c)) in lower)
    density = cliche_hits / max(1, len(words) / 1000)
    cliche_part = min(1.0, density / 5)
    details.append(f"штампы и клише: {cliche_hits} на тексте"
                   f" (~{density:.1f} на 1000 слов)")

    corpus_part = None
    if corpus_texts:
        doc_shingles = _shingles(words, 8)
        overlaps = []
        for text in corpus_texts:
            other = _shingles(_words(text), 8)
            overlaps.append(_jaccard(doc_shingles, other))
        corpus_part = max(overlaps) if overlaps else 0.0
        details.append(f"максимальное совпадение с локальным корпусом:"
                       f" {corpus_part:.1%}")

    if corpus_part is None:
        pct = round(100 * (0.65 * internal + 0.35 * cliche_part))
    else:
        pct = round(100 * (0.45 * internal + 0.20 * cliche_part
                           + 0.35 * corpus_part))
    return min(100, pct), details


def interpret_score(value):
    if value >= 75:
        return "высокий"
    if value >= 50:
        return "средний"
    return "низкий"


def interpret_borrowing(value):
    if value < 15:
        return "низкий"
    if value < 30:
        return "умеренный"
    return "высокий"


def analyze(md_text, corpus_texts=None, now_year=None):
    """Return {'relevance': (score, details), 'novelty': ..., 'borrowing': ...}."""
    now_year = now_year or datetime.date.today().year
    relevance, rel_details = _relevance(md_text, now_year)
    novelty, nov_details = _novelty(md_text)
    borrowing, bor_details = _borrowing(md_text, corpus_texts)
    return {
        "relevance": {"score": relevance, "details": rel_details,
                      "label": interpret_score(relevance)},
        "novelty": {"score": novelty, "details": nov_details,
                    "label": interpret_score(novelty)},
        "borrowing": {"percent": borrowing, "details": bor_details,
                      "label": interpret_borrowing(borrowing)},
    }


# ----------------------------------------------------------------- report

def report_text(result, source="", profile=""):
    """Render the assessment as a Markdown report (for downloading)."""
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    lines = ["# Отчёт об оценке статьи", ""]
    lines.append(f"- Создан: {stamp}")
    if source:
        lines.append(f"- Файл: {source}")
    if profile:
        lines.append(f"- Профиль правил: {profile}")
    lines += ["", "| Показатель | Значение | Интерпретация |", "|---|---|---|"]
    rel = result["relevance"]
    nov = result["novelty"]
    bor = result["borrowing"]
    lines.append(f"| Актуальность | {rel['score']} / 100 | {rel['label']} |")
    lines.append(f"| Новизна | {nov['score']} / 100 | {nov['label']} |")
    lines.append(f"| Заимствования | {bor['percent']} % | {bor['label']} |")
    lines.append("")
    for title, key in (("Актуальность", "relevance"), ("Новизна", "novelty"),
                       ("Заимствования", "borrowing")):
        block = result[key]
        value = block.get("score", block.get("percent"))
        unit = "%" if key == "borrowing" else "/100"
        lines.append(f"## {title}: {value}{unit}")
        lines.append("")
        lines += [f"- {d}" for d in block["details"]]
        lines.append("")
    methodology = (
        "Оценка — воспроизводимая локальная эвристика по тексту статьи:"
        " свежесть источников, тематические термины, маркеры новизны,"
        " повторы n-грамм, клише и (при наличии) сравнение с локальным"
        " корпусом. Это не замена системе «Антиплагиат» и не замена"
        " рецензии: итоговое решение остаётся за редакцией и авторами.")
    lines += ["## Методика", "", methodology, ""]
    return "\n".join(lines)
