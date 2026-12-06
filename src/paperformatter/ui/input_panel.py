"""Input panel widgets for the PaperFormatter UI.

Provides:
  - MarkdownEditor: text area for editing Markdown with word count
  - ImageUploader: file browser for images with preview
  - BibliographyManager: table for managing bibliography entries
  - RulesEditor: text area for editing rules/templates
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QLabel,
    QPushButton, QFileDialog, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QSpinBox
)
from PyQt6.QtWidgets import QListWidget, QInputDialog
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPixmap, QFont


class MarkdownEditor(QWidget):
    """QTextEdit wrapper for editing Markdown documents."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.editor = QTextEdit()
        self.editor.setPlaceholderText(
            "# Header\n\nPaste or type Markdown text for analysis...")
        self.editor.setFont(QFont("Consolas", 11))

        self.status_bar = QHBoxLayout()
        self.word_count_label = QLabel("Words: 0")
        self.char_count_label = QLabel("Chars: 0")
        self.line_count_label = QLabel("Lines: 0")
        self.status_bar.addWidget(self.word_count_label)
        self.status_bar.addSpacing(20)
        self.status_bar.addWidget(self.char_count_label)
        self.status_bar.addSpacing(20)
        self.status_bar.addWidget(self.line_count_label)
        self.status_bar.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.editor)
        layout.addLayout(self.status_bar)

        self.editor.textChanged.connect(self._update_status)
        self.editor.cursorPositionChanged.connect(self._update_status)

    def _update_status(self):
        text = self.editor.toPlainText()
        words = len(text.split()) if text.strip() else 0
        chars = len(text)
        lines = text.count("\n") + 1 if text else 0
        self.word_count_label.setText(f"Words: {words}")
        self.char_count_label.setText(f"Chars: {chars}")
        self.line_count_label.setText(f"Lines: {lines}")

    def get_text(self):
        """Return the current Markdown text."""
        return self.editor.toPlainText()

    def set_text(self, text):
        """Set the Markdown text."""
        self.editor.setPlainText(text)


