"""Роли пользователей: студент (ограниченный доступ) и аспирант (полный).

Роль определяет, какие функции приложения доступны пользователю.
Студент работает со статьёй: редактор, рисунки, литература, конвертация
в Word, форматирование готового .docx и просмотр правил. Аспиранту
дополнительно доступны правка правил в SQLite, ИИ-генерация,
регистрации/патенты и сборка диссертации.
"""
from dataclasses import dataclass
from enum import Enum


class Role(Enum):
    STUDENT = "student"
    ASPIRANT = "aspirant"


ROLE_LABELS = {
    Role.STUDENT: "Студент",
    Role.ASPIRANT: "Аспирант",
}

# Возможности, доступные всем (базовый набор студента).
BASE_FEATURES = frozenset({
    "edit_article",    # редактор статьи: открыть, править, сохранить
    "figures",         # вкладка рисунков и проверка целостности
    "references",      # вкладка литературы и добавление источников
    "convert_word",    # конвертация Markdown в Word
    "format_docx",     # форматирование готового .docx по правилам
    "view_rules",      # просмотр правил профиля
})

# Дополнительные возможности аспиранта.
ASPIRANT_FEATURES = BASE_FEATURES | {
    "edit_rules",      # сохранение изменений правил в SQLite
    "ai_generation",   # ИИ-переписывание и генерация
    "ip_docs",         # регистрации программ и патенты
    "dissertation",    # сборка диссертации из исходников
    "reports",         # выгрузка отчёта об оценке
}

ROLE_FEATURES = {
    Role.STUDENT: BASE_FEATURES,
    Role.ASPIRANT: ASPIRANT_FEATURES,
}


@dataclass(frozen=True)
class PermissionDenied:
    """Результат проверки права: reason пуст, если действие разрешено."""
    feature: str
    reason: str = ""

    @property
    def allowed(self):
        return not self.reason


@dataclass(frozen=True)
class RoleProfile:
    """Профиль роли: роль + набор разрешённых функций."""
    role: Role
    features: frozenset

    def can(self, feature):
        return feature in self.features

    def check(self, feature):
        """Вернуть PermissionDenied с причиной, если функция запрещена."""
        if self.can(feature):
            return PermissionDenied(feature)
        return PermissionDenied(
            feature,
            f"функция «{feature}» недоступна в роли "
            f"«{ROLE_LABELS[self.role]}» — требуется роль "
            f"«{ROLE_LABELS[Role.ASPIRANT]}»")


def get_profile(role):
    """Профиль по значению Role или по строке «student»/«aspirant»."""
    if isinstance(role, str):
        role = Role(role.lower())
    return RoleProfile(role, ROLE_FEATURES[role])


def default_profile():
    """Профиль по умолчанию — студент (наименьшие права)."""
    return get_profile(Role.STUDENT)
