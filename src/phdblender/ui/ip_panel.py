"""Панель «Регистрации и патенты»: серия текстов с выбором количества.

Позволяет указать тему, автора и сколько штук каждого вида документов
нужно сформировать (число вводится с клавиатуры в поле счётчика),
просмотреть каждый документ и сохранить серию в Markdown-файлы.
"""
from pathlib import Path

from PyQt6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSpinBox,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..ipdocs import (
    KIND_LABELS,
    generate_ip_documents,
    save_ip_documents,
)


class IPDocsPanel(QWidget):
    """Вкладка формирования текстов для регистраций программ и патентов."""

    def __init__(self, editor=None, parent=None):
        super().__init__(parent)
        self.editor = editor
        self.documents = []
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)

        form = QGroupBox("Формирование серии документов")
        form_layout = QVBoxLayout(form)

        topic_row = QHBoxLayout()
        topic_row.addWidget(QLabel("Тема исследования:"))
        self.topic_edit = QLineEdit()
        self.topic_edit.setPlaceholderText(
            "напр. «Агентные ИИ-системы для анализа кода»")
        topic_row.addWidget(self.topic_edit, stretch=1)
        form_layout.addLayout(topic_row)

        author_row = QHBoxLayout()
        author_row.addWidget(QLabel("Автор:"))
        self.author_edit = QLineEdit()
        self.author_edit.setPlaceholderText("Фамилия И. О.")
        author_row.addWidget(self.author_edit, stretch=1)
        form_layout.addLayout(author_row)

        counts_row = QHBoxLayout()
        counts_row.addWidget(QLabel("Регистраций программ:"))
        self.software_spin = QSpinBox()
        self.software_spin.setRange(0, 50)
        self.software_spin.setValue(1)
        self.software_spin.setKeyboardTracking(True)
        self.software_spin.setToolTip("Введите число с клавиатуры")
        counts_row.addWidget(self.software_spin)
        counts_row.addWidget(QLabel("Патентов:"))
        self.patent_spin = QSpinBox()
        self.patent_spin.setRange(0, 50)
        self.patent_spin.setValue(1)
        self.patent_spin.setKeyboardTracking(True)
        self.patent_spin.setToolTip("Введите число с клавиатуры")
        counts_row.addWidget(self.patent_spin)
        self.generate_button = QPushButton("Сформировать")
        self.generate_button.clicked.connect(self.generate)
        counts_row.addWidget(self.generate_button)
        counts_row.addStretch()
        form_layout.addLayout(counts_row)
        root.addWidget(form)

        body = QHBoxLayout()
        left = QVBoxLayout()
        left.addWidget(QLabel("Сформированные документы:"))
        self.docs_list = QListWidget()
        self.docs_list.currentRowChanged.connect(self.show_document)
        left.addWidget(self.docs_list)
        body.addLayout(left, stretch=1)

        right = QVBoxLayout()
        right.addWidget(QLabel("Просмотр:"))
        self.preview = QTextBrowser()
        right.addWidget(self.preview, stretch=1)
        body.addLayout(right, stretch=2)
        root.addLayout(body, stretch=1)

        buttons = QHBoxLayout()
        self.insert_button = QPushButton("Вставить все в статью")
        self.insert_button.clicked.connect(self.insert_into_editor)
        self.save_button = QPushButton("Сохранить серию в каталог…")
        self.save_button.clicked.connect(self.save_series)
        buttons.addWidget(self.insert_button)
        buttons.addWidget(self.save_button)
        buttons.addStretch()
        self.status_label = QLabel("Документов не сформировано.")
        buttons.addWidget(self.status_label, stretch=1)
        root.addLayout(buttons)

    # ------------------------------------------------------------- actions

    def generate(self):
        """Сформировать серию документов по текущим настройкам."""
        self.documents = generate_ip_documents(
            topic=self.topic_edit.text().strip(),
            software_count=self.software_spin.value(),
            patent_count=self.patent_spin.value(),
            author=self.author_edit.text().strip(),
        )
        self.docs_list.clear()
        for document in self.documents:
            self.docs_list.addItem(
                f"{KIND_LABELS[document.kind]} №{document.index}: "
                f"{document.title}")
        count = len(self.documents)
        self.status_label.setText(f"Сформировано документов: {count}.")
        if self.documents:
            self.docs_list.setCurrentRow(0)
        return self.documents

    def show_document(self, row):
        if 0 <= row < len(self.documents):
            self.preview.setPlainText(self.documents[row].text)

    def insert_into_editor(self):
        if not self.documents:
            self.generate()
        if not self.documents or self.editor is None:
            return
        self.editor.appendPlainText("\n" + "\n\n".join(
            document.text for document in self.documents))
        self.status_label.setText(
            f"Вставлено документов в статью: {len(self.documents)}.")

    def save_series(self, out_dir=None):
        """Сохранить серию .md-файлами; имена пригодны для сборки диссертации."""
        if not self.documents:
            self.generate()
        if not self.documents:
            return []
        if out_dir is None:
            start = str(Path.cwd() / "data" / "papers")
            out_dir = QFileDialog.getExistingDirectory(
                self, "Каталог для сохранения серии", start)
            if not out_dir:
                return []
        paths = save_ip_documents(self.documents, Path(out_dir))
        self.status_label.setText(f"Сохранено файлов: {len(paths)} "
                                  f"в {out_dir}.")
        return paths
