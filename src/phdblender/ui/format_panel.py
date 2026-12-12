"""Панель «Форматирование DOCX»: загрузить документ, показать его и
привести оформление к правилам профиля кнопкой «Форматировать».
"""
from pathlib import Path
from zipfile import BadZipFile

from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..docx_formatter import (
    DOCX_FILTER,
    describe_document,
    document_preview,
    format_document,
    format_report_text,
)

DOCX_ERRORS = (OSError, BadZipFile, ValueError, KeyError)


class FormatPanel(QWidget):
    """Вкладка форматирования готового .docx по правилам из SQLite."""

    def __init__(self, window=None, parent=None):
        super().__init__(parent)
        self.window = window
        self.doc_path = None
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)

        load_group = QGroupBox("Документ")
        load_layout = QVBoxLayout(load_group)
        load_row = QHBoxLayout()
        self.load_button = QPushButton("Загрузить документ…")
        self.load_button.clicked.connect(self.browse_document)
        load_row.addWidget(self.load_button)
        load_row.addStretch()
        load_layout.addLayout(load_row)
        self.info_label = QLabel("Документ не загружен.")
        self.info_label.setWordWrap(True)
        load_layout.addWidget(self.info_label)
        root.addWidget(load_group)

        rules_row = QHBoxLayout()
        rules_row.addWidget(QLabel("Профиль правил:"))
        self.profile_combo = QComboBox()
        rules_row.addWidget(self.profile_combo, stretch=1)
        self.format_button = QPushButton("Форматировать")
        self.format_button.clicked.connect(self.format)
        self.format_button.setEnabled(False)
        rules_row.addWidget(self.format_button)
        root.addLayout(rules_row)

        root.addWidget(QLabel("Содержимое документа (стиль | текст):"))
        self.preview = QTextBrowser()
        root.addWidget(self.preview, stretch=1)

        root.addWidget(QLabel("Отчёт о форматировании:"))
        self.report = QTextBrowser()
        self.report.setMaximumHeight(120)
        root.addWidget(self.report)

    # ------------------------------------------------------------- loading

    def browse_document(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Загрузить документ Word", "", DOCX_FILTER)
        if path:
            self.load_document(Path(path))

    def load_document(self, path):
        try:
            info = describe_document(path)
        except DOCX_ERRORS as exc:
            self.info_label.setText(f"Не удалось открыть документ: {exc}")
            return None
        self.doc_path = Path(path)
        page = info["page"]
        self.info_label.setText(
            f"{self.doc_path.name}: абзацев {info['paragraphs']}, "
            f"таблиц {info['tables']}, разделов {info['sections']}; "
            f"страница {page['width_cm']}×{page['height_cm']} см, "
            f"поля {page['margin_left_cm']}/{page['margin_right_cm']}/"
            f"{page['margin_top_cm']}/{page['margin_bottom_cm']} см; "
            f"стили: {', '.join(info['styles']) or '—'}")
        lines = [f"<b>{style}</b> — {text}" for style, text
                 in document_preview(self.doc_path)]
        self.preview.setHtml("<br>".join(lines))
        self.format_button.setEnabled(self._allowed())
        self.report.setPlainText("")
        return self.doc_path

    # ----------------------------------------------------------- formatting

    def reload_profiles(self, profiles):
        current = self.current_profile()
        self.profile_combo.clear()
        self.profile_combo.addItems(profiles)
        if current in profiles:
            self.profile_combo.setCurrentText(current)

    def current_profile(self):
        return self.profile_combo.currentText()

    def format(self):
        if self.doc_path is None:
            return None
        if not self._allowed():
            self.report.setPlainText(
                "Форматирование недоступно в текущей роли.")
            return None
        out_path = self.doc_path.with_name(
            f"{self.doc_path.stem}_formatted{self.doc_path.suffix}")
        try:
            out_path, report = format_document(
                self.doc_path, self.window.conn, profile=self.current_profile(),
                out_path=out_path)
        except DOCX_ERRORS as exc:
            self.report.setPlainText(f"Ошибка форматирования: {exc}")
            return None
        self.report.setPlainText(format_report_text(out_path, report))
        return out_path

    def _allowed(self):
        window = self.window
        if window is None:
            return True
        profile = getattr(window, "role_profile", None)
        if profile is None:
            return True
        return profile.can("format_docx")
