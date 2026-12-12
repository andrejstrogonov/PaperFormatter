"""Degree application model and checks generated from docs/diagrams."""
from .checks import (
                     DegreeRequirements,
                     ValidationResult,
                     check_ai_entry,
                     import_review,
                     missing_external_reviews,
                     originality_passes,
)
from .models import (
                     AI_STAGES,
                     AIUsageEntry,
                     Candidate,
                     DegreeMode,
                     ExternalReview,
                     ExternalReviewer,
                     MatchedFragment,
                     OriginalityReport,
                     ReviewTarget,
                     Supervisor,
)

__all__ = [
    "AI_STAGES", "AIUsageEntry", "Candidate", "DegreeMode",
    "DegreeRequirements", "ExternalReview", "ExternalReviewer",
    "MatchedFragment", "OriginalityReport", "ReviewTarget", "Supervisor",
    "ValidationResult", "check_ai_entry", "import_review",
    "missing_external_reviews", "originality_passes",
]
