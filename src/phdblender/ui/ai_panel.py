"""AI generation/rewriting panel for the PhdBlender editor.

The panel talks to any OpenAI-compatible model backend (models launched in
Docker, e.g. Ollama/LocalAI/vLLM, or hosted OpenAI/other APIs), rewrites or
generates document parts and inserts the result into the Markdown editor.
All requests go through a background worker thread so the interface stays
responsive, and responses are cached in a document store (MongoDB or a local
JSON file) so identical requests are served instantly.
"""
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..docstore import get_cache
from ..llm import LLMClient, rewrite_document, settings_from_env

PRESET_REWRITE_SELECTION = "Переписать выделенный фрагмент"
PRESET_REWRITE_DOCUMENT = "Переписать весь документ (структуру сохранить)"
PRESET_SKELETON = "Создать скелет статьи по теме"
PRESET_ABSTRACT = "Аннотация и ключевые слова"
PRESET_SECTION = "Написать раздел статьи"


class RewriteWorker(QThread):
    """Runs one LLM job off the GUI thread."""

    succeeded = pyqtSignal(str)
    failed = pyqtSignal(str)
    progressed = pyqtSignal(str)

    def __init__(self, job, parent=None):
        super().__init__(parent)
        self._job = job

    def run(self):
        try:
            self.progressed.emit("Идёт обращение к модели…")
            result = self._job()
            self.succeeded.emit(result)
        except Exception as exc:  # noqa: BLE001 - любой сбой бэкенда на панель
            self.failed.emit(str(exc))


class AIPanel(QWidget):
    """Текстовый блок «ИИ-генерация» под редактором статьи."""

    def __init__(self, editor, cache=None, cache_path=None, parent=None):
        super().__init__(parent)
        self.editor = editor
        self.cache = cache if cache is not None \
            else get_cache(path=cache_path)
        self._client = None
        self._worker = None
        self._build_ui()
        self._refresh_cache_label()

    # ------------------------------------------------------------------ UI

    def _build_ui(self):
        root = QVBoxLayout(self)

        connection = QGroupBox("Подключение (любой OpenAI-совместимый API)")
        grid = QVBoxLayout(connection)
        defaults = settings_from_env()

        url_row = QHBoxLayout()
        url_row.addWidget(QLabel("URL:"))
        self.base_url_edit = QLineEdit(defaults.base_url)
        self.base_url_edit.setPlaceholderText(
            "http://127.0.0.1:11434/v1 — Ollama в Docker, любая OpenAI API")
        url_row.addWidget(self.base_url_edit, stretch=1)
        grid.addLayout(url_row)

        model_row = QHBoxLayout()
        model_row.addWidget(QLabel("Модель:"))
        self.model_edit = QLineEdit(defaults.model)
        self.model_edit.setPlaceholderText("llama3.2, qwen2.5:7b, gpt-4o-mini…")
        model_row.addWidget(self.model_edit, stretch=1)
        grid.addLayout(model_row)

        key_row = QHBoxLayout()
        key_row.addWidget(QLabel("API ключ:"))
        self.key_edit = QLineEdit(defaults.api_key)
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.show_key_check = QCheckBox("показать")
        self.show_key_check.toggled.connect(
            lambda on: self.key_edit.setEchoMode(
                QLineEdit.EchoMode.Normal if on
                else QLineEdit.EchoMode.Password))
        key_row.addWidget(self.key_edit, stretch=1)
        key_row.addWidget(self.show_key_check)
        grid.addLayout(key_row)

        params_row = QHBoxLayout()
        params_row.addWidget(QLabel("Температура:"))
        self.temperature_spin = QDoubleSpinBox()
        self.temperature_spin.setRange(0.0, 2.0)
        self.temperature_spin.setSingleStep(0.1)
        self.temperature_spin.setValue(defaults.temperature)
        params_row.addWidget(self.temperature_spin)
        params_row.addWidget(QLabel("Макс. токенов:"))
        self.max_tokens_spin = QSpinBox()
        self.max_tokens_spin.setRange(64, 16384)
        self.max_tokens_spin.setSingleStep(128)
        self.max_tokens_spin.setValue(defaults.max_tokens)
        params_row.addWidget(self.max_tokens_spin)
        self.ping_button = QPushButton("Проверить ключ/соединение")
        self.ping_button.clicked.connect(self.ping)
        params_row.addWidget(self.ping_button)
        self.ping_label = QLabel("")
        params_row.addWidget(self.ping_label, stretch=1)
        grid.addLayout(params_row)
        root.addWidget(connection)

        job_group = QGroupBox("Генерация и правка")
        job_grid = QVBoxLayout(job_group)

        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("Действие:"))
        self.preset_combo = QComboBox()
        self.preset_combo.addItems([
            PRESET_REWRITE_SELECTION,
            PRESET_REWRITE_DOCUMENT,
            PRESET_SKELETON,
            PRESET_ABSTRACT,
            PRESET_SECTION,
        ])
        self.preset_combo.currentTextChanged.connect(self._preset_changed)
        preset_row.addWidget(self.preset_combo, stretch=1)
        job_grid.addLayout(preset_row)

        self.topic_row = QWidget()
        topic_layout = QHBoxLayout(self.topic_row)
        topic_layout.setContentsMargins(0, 0, 0, 0)
        topic_layout.addWidget(QLabel("Тема:"))
        self.topic_edit = QLineEdit()
        self.topic_edit.setPlaceholderText("напр. «Усечение контекста в LLM-анализе кода»")
        topic_layout.addWidget(self.topic_edit, stretch=1)
        job_grid.addWidget(self.topic_row)

        self.section_row = QWidget()
        section_layout = QHBoxLayout(self.section_row)
        section_layout.setContentsMargins(0, 0, 0, 0)
        section_layout.addWidget(QLabel("Раздел:"))
        self.section_edit = QLineEdit()
        self.section_edit.setPlaceholderText("напр. «Методика эксперимента»")
        section_layout.addWidget(self.section_edit, stretch=1)
        job_grid.addWidget(self.section_row)

        self.instruction_label = QLabel("Инструкция к переписыванию:")
        job_grid.addWidget(self.instruction_label)
        self.instruction_edit = QPlainTextEdit()
        self.instruction_edit.setPlaceholderText(
            "напр. «Убери канцелярит, сократи вдвое, сохрани все цифры» (необязательно)")
        self.instruction_edit.setMaximumHeight(64)
        job_grid.addWidget(self.instruction_edit)

        run_row = QHBoxLayout()
        self.run_button = QPushButton("Выполнить")
        self.run_button.clicked.connect(self.run_job)
        run_row.addWidget(self.run_button)
        self.status_label = QLabel("Готово.")
        run_row.addWidget(self.status_label, stretch=1)
        job_grid.addLayout(run_row)
        root.addWidget(job_group)

        result_group = QGroupBox("Результат")
        result_layout = QVBoxLayout(result_group)
        self.result_edit = QPlainTextEdit()
        self.result_edit.setPlaceholderText("Здесь появится результат…")
        result_layout.addWidget(self.result_edit, stretch=1)
        result_buttons = QHBoxLayout()
        self.replace_button = QPushButton("Заменить выделение/вставить в курсор")
        self.replace_button.clicked.connect(self.insert_at_cursor)
        self.insert_start_button = QPushButton("Вставить в начало")
        self.insert_start_button.clicked.connect(
            lambda: self.insert_into(0))
        self.insert_end_button = QPushButton("Вставить в конец")
        self.insert_end_button.clicked.connect(self.insert_into_end)
        for button in (self.replace_button, self.insert_start_button,
                       self.insert_end_button):
            result_buttons.addWidget(button)
        result_buttons.addStretch()
        result_layout.addLayout(result_buttons)
        root.addWidget(result_group, stretch=1)

        cache_row = QHBoxLayout()
        cache_row.addWidget(QLabel("Кэш ответов (документная СУБД):"))
        self.cache_label = QLabel("")
        cache_row.addWidget(self.cache_label, stretch=1)
        refresh_cache = QPushButton("Обновить")
        refresh_cache.clicked.connect(self._refresh_cache_label)
        clear_cache = QPushButton("Очистить кэш")
        clear_cache.clicked.connect(self._clear_cache)
        cache_row.addWidget(refresh_cache)
        cache_row.addWidget(clear_cache)
        root.addLayout(cache_row)

        self._preset_changed(self.preset_combo.currentText())

    def _preset_changed(self, text):
        editing = text in (PRESET_REWRITE_SELECTION, PRESET_REWRITE_DOCUMENT)
        self.topic_row.setVisible(text in (PRESET_SKELETON, PRESET_ABSTRACT))
        self.section_row.setVisible(text == PRESET_SECTION)
        self.instruction_label.setVisible(editing)
        self.instruction_edit.setVisible(editing)

    # ------------------------------------------------------------------ cache

    def _refresh_cache_label(self):
        stats = self.cache.stats() if self.cache is not None else {}
        self.cache_label.setText(
            f"{stats.get('backend', '-')}, записей: {stats.get('entries', 0)}")

    def _clear_cache(self):
        if self.cache is None:
            return
        self.cache.clear()
        self._refresh_cache_label()
        self.status_label.setText("Кэш очищен.")

    # ------------------------------------------------------------------ client

    def _make_client(self):
        base_url = self.base_url_edit.text().strip() or None
        model = self.model_edit.text().strip() or None
        api_key = self.key_edit.text().strip()
        settings = settings_from_env(
            base_url=base_url, model=model, api_key=api_key,
            temperature=self.temperature_spin.value(),
            max_tokens=self.max_tokens_spin.value())
        return LLMClient(settings, cache=self.cache)

    def ping(self):
        client = self._make_client()
        self.ping_label.setText("проверка…")
        try:
            ok = client.ping()
        except Exception as exc:  # noqa: BLE001 - любой сбой соединения на панель
            self.ping_label.setText(f"ошибка: {exc}")
            return
        label = ("соединение OK, модель отвечает" if ok
                 else "endpoint недоступен или модель не отвечает")
        self.ping_label.setText(label)

    # ------------------------------------------------------------------ jobs

    def _document_text(self):
        text = self.editor.toPlainText()
        return text[:24000]

    def run_job(self):
        preset = self.preset_combo.currentText()
        client = self._make_client()
        topic = self.topic_edit.text().strip()
        section = self.section_edit.text().strip()
        instruction = self.instruction_edit.toPlainText().strip()

        if preset == PRESET_REWRITE_SELECTION:
            cursor = self.editor.textCursor()
            selected = cursor.selectedText()
            if not selected:
                self.status_label.setText("Сначала выделите фрагмент текста.")
                return
            job = lambda: client.rewrite(selected, instruction or None)
        elif preset == PRESET_REWRITE_DOCUMENT:
            text = self.editor.toPlainText()
            if not text.strip():
                self.status_label.setText("Документ пуст.")
                return
            job = lambda: rewrite_document(client, text, instruction or None)
        elif preset == PRESET_SKELETON:
            if not topic:
                self.status_label.setText("Укажите тему статьи.")
                return
            job = lambda: client.generate_skeleton(topic)
        elif preset == PRESET_ABSTRACT:
            if not topic:
                self.status_label.setText("Укажите название/тему статьи.")
                return
            job = lambda: client.generate_abstract(
                topic, topic, text=self._document_text())
        else:  # PRESET_SECTION
            if not section:
                self.status_label.setText("Укажите название раздела.")
                return
            job = lambda: client.generate_section(
                section, context=self._document_text())

        self._run(job)

    def _run(self, job):
        if self._worker is not None and self._worker.isRunning():
            self.status_label.setText("Ещё выполняется предыдущий запрос…")
            return
        self.run_button.setEnabled(False)
        self.status_label.setText("Выполняется…")
        worker = RewriteWorker(job, self)
        worker.progressed.connect(self.status_label.setText)
        worker.succeeded.connect(self._on_success)
        worker.failed.connect(self._on_failure)
        worker.finished.connect(self._on_finished)
        self._worker = worker
        worker.start()

    # -------------------------------------------------------------- callbacks

    def _on_success(self, result):
        self.result_edit.setPlainText(result)
        self.status_label.setText("Готово. Ответ закеширован для ускорения.")

    def _on_failure(self, message):
        self._refresh_cache_label()
        QMessageBox.warning(self, "Ошибка модели",
                            message or "Не удалось получить ответ модели.\n"
                            "Проверьте URL и имя модели (кнопка «Проверить…»).")
        self.status_label.setText("Ошибка.")

    def _on_finished(self):
        self.run_button.setEnabled(True)
        self._refresh_cache_label()

    # -------------------------------------------------------------- insertion

    def insert_at_cursor(self):
        result = self.result_edit.toPlainText()
        if not result:
            return
        cursor = self.editor.textCursor()
        if cursor.hasSelection():
            cursor.insertText(result)
        else:
            cursor.insertText(result)
        self.editor.setTextCursor(cursor)
        self.status_label.setText("Вставлено в позицию курсора.")

    def insert_into_beginning(self):
        self.insert_into(0)

    def insert_into_end(self):
        self.insert_into(len(self.editor.toPlainText()))

    def insert_into(self, position):
        result = self.result_edit.toPlainText()
        if not result:
            return
        text = self.editor.toPlainText()
        self.editor.setPlainText(text[:position] + result + text[position:])
        self.status_label.setText("Вставлено в результат.")
