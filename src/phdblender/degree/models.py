"""Domain model of a degree application (docs/diagrams/02-class-model.puml)."""
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from pathlib import Path


class DegreeMode(Enum):
    STUDENT = "student"
    ASPIRANT = "aspirant"


class ReviewTarget(Enum):
    DISSERTATION = "dissertation"
    ABSTRACT = "abstract"


AI_STAGES = ("план", "черновик", "перевод", "редактура")


@dataclass(frozen=True)
class Candidate:
    full_name: str
    university: str
    degree_program: str


@dataclass(frozen=True)
class Supervisor:
    full_name: str
    position: str


@dataclass(frozen=True)
class ExternalReviewer:
    full_name: str
    organization: str
    position: str


@dataclass(frozen=True)
class ExternalReview:
    """Отзыв, написанный рецензентом; система только принимает файл."""
    reviewer: ExternalReviewer
    target: ReviewTarget
    received_date: date
    file_path: Path


@dataclass(frozen=True)
class MatchedFragment:
    text: str
    source_ref: str
    is_cited_correctly: bool


@dataclass(frozen=True)
class OriginalityReport:
    """Отчёт внешней системы проверки; текст системой не меняется."""
    source: str
    similarity_percent: float
    checked_at: date
    fragments: list[MatchedFragment] = field(default_factory=list)


@dataclass(frozen=True)
class AIUsageEntry:
    tool: str
    stage: str
    description: str
    verified_by: str
