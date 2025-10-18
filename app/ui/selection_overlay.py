from PySide6.QtWidgets import QDialog
from PySide6.QtCore import Qt, QRect, QPoint
from PySide6.QtGui import QPainter, QColor, QPen, QGuiApplication

class SelectionOverlay(QDialog):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowState(Qt.WindowFullScreen)
        self._start: QPoint | None = None
        self._end: QPoint | None = None
        self._bg = QGuiApplication.primaryScreen().grabWindow(0)

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self._start = ev.pos()
            self._end = ev.pos()
            self.update()

    def mouseMoveEvent(self, ev):
        if self._start:
            self._end = ev.pos()
            self.update()

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.LeftButton and self._start and self._end:
            r = self._normalized_rect()
            self.selected_rect = r
            self.accept()

    def _normalized_rect(self) -> QRect:
        r = QRect(self._start, self._end)
        return r.normalized()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.drawPixmap(0, 0, self._bg)
        p.fillRect(self.rect(), QColor(0, 0, 0, 120))
        if self._start and self._end:
            r = self._normalized_rect()
            p.setCompositionMode(QPainter.CompositionMode_Clear)
            p.fillRect(r, QColor(0, 0, 0, 0))
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            p.setPen(QPen(QColor(255, 255, 255, 230), 2))
            p.drawRect(r)
