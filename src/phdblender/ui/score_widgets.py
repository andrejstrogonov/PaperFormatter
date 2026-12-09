"""Circular score gauges for the evaluation panel.

Provides:
  - ScoreGauge: a 0..100 circular gauge with threshold colour coding;
  - ScoreBoard: three gauges (relevance, novelty, borrowing %) side by side.
"""
from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt, pyqtProperty
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QHBoxLayout, QWidget

_GREEN = QColor(46, 125, 50)
_YELLOW = QColor(249, 168, 37)
_RED = QColor(198, 40, 40)
_TRACK = QColor(225, 225, 225)
_TEXT = QColor(33, 33, 33)


class ScoreGauge(QWidget):
    """A circular 0..100 gauge that colour-codes the current value.

    ``positive=True`` means a high value is good (relevance, novelty).
    ``positive=False`` means a low value is good (borrowing percent).
    """

    def __init__(self, label, positive=True, unit="", parent=None):
        super().__init__(parent)
        self._label = label
        self._positive = positive
        self._unit = unit
        self._value = 0.0
        self._color = _GREEN
        self._animation = None
        self.setMinimumSize(150, 150)

    # -- public API -------------------------------------------------------

    @property
    def value(self):
        return self._value

    def set_value(self, value):
        value = max(0.0, min(100.0, float(value)))
        self._value = value
        self._color = self._color_for(value)
        self.update()

    def animate_to(self, target, duration_ms=600):
        """Smoothly animate to ``target`` without blocking the event loop."""
        anim = QPropertyAnimation(self, b"gaugeValue", self)
        anim.setDuration(int(duration_ms))
        anim.setStartValue(self._value)
        anim.setEndValue(max(0.0, min(100.0, float(target))))
        anim.setEasingCurve(QEasingCurve.Type.OutQuad)
        anim.finished.connect(lambda: self._color_for_update())
        self._animation = anim  # keep reference while running
        anim.start()

    def _color_for_update(self):
        self._color = self._color_for(self._value)
        self.update()

    # -- colour threshold -------------------------------------------------

    def _color_for(self, value):
        goodness = value if self._positive else 100 - value
        if goodness >= 60:
            return _GREEN
        if goodness >= 35:
            return _YELLOW
        return _RED

    # -- Qt plumbing ------------------------------------------------------

    def _get_value(self):
        return self._value

    gaugeValue = pyqtProperty(float, fget=_get_value, fset=set_value)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        side = min(self.width(), self.height())
        pen_width = max(10, side // 12)
        label_band = max(24, side // 6)
        dial = max(0, min(self.width(), self.height() - label_band)
                   - 2 * pen_width)
        diameter = dial + 2 * pen_width
        left = (self.width() - diameter) // 2
        top = pen_width + label_band // 2
        rect = self.rect().adjusted(left, top,
                                    left - self.width() + diameter,
                                    top - self.height() + diameter)

        # track ring
        painter.setPen(QPen(_TRACK, pen_width, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap))
        painter.drawArc(rect, 0, 360 * 16)

        # progress arc (clockwise from the top)
        span = int(-self._value / 100.0 * 360 * 16)
        painter.setPen(QPen(self._color, pen_width, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap))
        painter.drawArc(rect, 90 * 16, span)

        # centre number
        painter.setPen(_TEXT)
        font = painter.font()
        font.setBold(True)
        font.setPointSizeF(max(18.0, side * 0.20))
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter,
                         f"{self._value:.0f}")

        # unit + label under the dial
        font.setBold(False)
        font.setPointSizeF(max(9.0, side * 0.09))
        painter.setFont(font)
        text_rect = self.rect().adjusted(0, 0, 0, -(side // 8))
        label = self._label if not self._unit else f"{self._label}, {self._unit}"
        painter.drawText(text_rect,
                         Qt.AlignmentFlag.AlignHCenter
                         | Qt.AlignmentFlag.AlignBottom, label)


class ScoreBoard(QWidget):
    """Three gauges: relevance, novelty and borrowing percentage."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.relevance_gauge = ScoreGauge("Актуальность", positive=True)
        self.novelty_gauge = ScoreGauge("Новизна", positive=True)
        self.borrowing_gauge = ScoreGauge("Заимствования", positive=False,
                                          unit="%")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        for gauge in (self.relevance_gauge, self.novelty_gauge,
                      self.borrowing_gauge):
            layout.addWidget(gauge)

    def set_scores(self, relevance, novelty, borrowing):
        self.relevance_gauge.set_value(relevance)
        self.novelty_gauge.set_value(novelty)
        self.borrowing_gauge.set_value(borrowing)

    def animate_scores(self, relevance, novelty, borrowing):
        self.relevance_gauge.animate_to(relevance)
        self.novelty_gauge.animate_to(novelty)
        self.borrowing_gauge.animate_to(borrowing)
