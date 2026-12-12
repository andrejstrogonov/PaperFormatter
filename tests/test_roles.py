"""Тесты ролей: студент (ограниченный доступ) и аспирант (полный)."""
import pytest

from phdblender.roles import (
    ASPIRANT_FEATURES,
    BASE_FEATURES,
    ROLE_LABELS,
    Role,
    RoleProfile,
    default_profile,
    get_profile,
)


def test_student_has_base_features_only():
    student = get_profile(Role.STUDENT)
    assert student.features == BASE_FEATURES
    assert student.can("edit_article")
    assert student.can("format_docx")
    assert student.can("convert_word")
    assert student.can("view_rules")
    assert not student.can("edit_rules")
    assert not student.can("ai_generation")
    assert not student.can("ip_docs")
    assert not student.can("dissertation")
    assert not student.can("reports")


def test_aspirant_has_full_access():
    aspirant = get_profile(Role.ASPIRANT)
    assert ASPIRANT_FEATURES.issuperset(BASE_FEATURES)
    assert aspirant.features == ASPIRANT_FEATURES
    for feature in ("edit_article", "edit_rules", "ai_generation", "ip_docs",
                    "dissertation", "reports", "format_docx"):
        assert aspirant.can(feature)


def test_check_returns_denial_with_reason():
    student = get_profile(Role.STUDENT)
    allowed = student.check("format_docx")
    assert allowed.allowed
    denied = student.check("dissertation")
    assert not denied.allowed
    assert "dissertation" in denied.reason
    assert "Аспирант" in denied.reason


def test_get_profile_accepts_strings():
    assert get_profile("student").role is Role.STUDENT
    assert get_profile("ASPIRANT").role is Role.ASPIRANT
    with pytest.raises(ValueError):
        get_profile("teacher")


def test_default_profile_is_student():
    profile = default_profile()
    assert profile.role is Role.STUDENT
    assert isinstance(profile, RoleProfile)


def test_role_labels_cover_all_roles():
    for role in Role:
        assert role in ROLE_LABELS
    assert ROLE_LABELS[Role.STUDENT] == "Студент"
    assert ROLE_LABELS[Role.ASPIRANT] == "Аспирант"
