"""Checks from the activity diagrams 03, 05 and 06."""
from dataclasses import dataclass, field

from .models import (AI_STAGES, AIUsageEntry, DegreeMode, ExternalReview,
                     OriginalityReport, ReviewTarget)


STUDENT_ZERO_COUNTS = (
    "m (публикации ВАК)", "p (патенты)", "k (внешние отзывы)")


@dataclass(frozen=True)
class DegreeRequirements:
    """Counts n, m, p, k from the degree regulation (diagram 03)."""
    mode: DegreeMode
    articles_count: int
    vak_publications_count: int = 0
    patents_count: int = 0
    external_reviews_count: int = 0

    def validate(self):
        errors = []
        counts = {
            "n (статьи в вестник)": self.articles_count,
            "m (публикации ВАК)": self.vak_publications_count,
            "p (патенты)": self.patents_count,
            "k (внешние отзывы)": self.external_reviews_count,
        }
        for name, value in counts.items():
            if value < 0:
                errors.append(f"{name} не может быть отрицательным")
        if self.mode is DegreeMode.STUDENT:
            for name in STUDENT_ZERO_COUNTS:
                if counts[name]:
                    errors.append(f"для студента {name} должно быть 0")
        return ValidationResult(errors=errors)


@dataclass(frozen=True)
class ValidationResult:
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self):
        return not self.errors


def missing_external_reviews(requirements, reviews):
    """Сколько отзывов ещё нужно загрузить для диссертации и автореферата."""
    needed = requirements.external_reviews_count
    received = sum(1 for review in reviews
                   if review.target in (ReviewTarget.DISSERTATION,
                                        ReviewTarget.ABSTRACT))
    return max(needed - received, 0)


def import_review(review):
    """Проверяет файл, полученный от рецензента, перед добавлением в пакет."""
    errors = []
    if not review.file_path.is_file():
        errors.append(f"файл отзыва не найден: {review.file_path}")
    if review.target not in ReviewTarget:
        errors.append("неизвестный объект отзыва")
    return ValidationResult(errors=errors)


def originality_passes(report, threshold_percent):
    """Порог задаётся правилами журнала или вуза (diagram 05)."""
    return report.similarity_percent <= threshold_percent


def check_ai_entry(entry):
    errors = []
    if entry.stage not in AI_STAGES:
        errors.append(f"этап {entry.stage!r} не из списка {AI_STAGES}")
    if not entry.verified_by.strip():
        errors.append("не указан автор, проверивший текст")
    return ValidationResult(errors=errors)
