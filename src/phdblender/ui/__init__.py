"""PyQt6 UI for PhdBlender.

Split-panel interface:
  - Left side: Markdown editor (.md/.txt), image uploader, bibliography
    manager and the template formatting rules (SQLite, editable).
  - Right side: circular gauges for relevance, novelty and borrowing
    percent, a detailed breakdown and a downloadable report.
"""
import sys

from .ai_panel import AIPanel
from .main_window import MainWindow, PhdBlenderWindow, ReferenceDialog
from .score_widgets import ScoreBoard, ScoreGauge

__all__ = ["AIPanel", "MainWindow", "PhdBlenderWindow", "ReferenceDialog",
           "ScoreBoard", "ScoreGauge", "run"]


def run(argv=None):
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(
        argv if argv is not None else sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
