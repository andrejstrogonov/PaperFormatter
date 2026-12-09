from datetime import date

from phdblender.degree import (AIUsageEntry, DegreeMode, DegreeRequirements,
                               ExternalReview, ExternalReviewer,
                               OriginalityReport, ReviewTarget,
                               check_ai_entry, import_review,
                               missing_external_reviews, originality_passes)

REVIEWER = ExternalReviewer("Петров П. П.", "ВУЗ", "профессор")


def test_student_must_have_zero_vak_patents_reviews():
    req = DegreeRequirements(DegreeMode.STUDENT, articles_count=2,
                             vak_publications_count=1)
    assert not req.validate().ok


def test_student_with_only_articles_is_valid():
    req = DegreeRequirements(DegreeMode.STUDENT, articles_count=2)
    assert req.validate().ok


def test_negative_counts_are_rejected():
    req = DegreeRequirements(DegreeMode.ASPIRANT, articles_count=-1)
    assert not req.validate().ok


def test_missing_reviews_counts_only_dissertation_and_abstract(tmp_path):
    req = DegreeRequirements(DegreeMode.ASPIRANT, articles_count=2,
                             external_reviews_count=2)
    path = tmp_path / "review.docx"
    path.write_text("x", encoding="utf-8")
    review = ExternalReview(REVIEWER, ReviewTarget.DISSERTATION,
                            date(2025, 1, 1), path)
    assert missing_external_reviews(req, [review]) == 1
    assert missing_external_reviews(req, []) == 2


def test_import_review_rejects_missing_file(tmp_path):
    review = ExternalReview(REVIEWER, ReviewTarget.ABSTRACT,
                            date(2025, 1, 1), tmp_path / "none.docx")
    assert not import_review(review).ok


def test_originality_threshold_is_applied():
    report = OriginalityReport("система", 12.5, date(2025, 1, 1))
    assert originality_passes(report, 15)
    assert not originality_passes(report, 10)


def test_ai_entry_requires_known_stage_and_author():
    good = AIUsageEntry("LLM", "редактура", "правка стиля", "Иванов И. И.")
    bad = AIUsageEntry("LLM", "неизвестно", "правка", "  ")
    assert check_ai_entry(good).ok
    assert len(check_ai_entry(bad).errors) == 2
