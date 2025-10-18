from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QColor, QFont, QPolygonF
import math

try:
    import win32con, win32gui
except Exception:
    win32con = None
    win32gui = None

class OverlayWindow(QWidget):
    def __init__(self, state):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Chess Overlay")
        self.state = state
        self.status_text = "Idle"
        self._pvs = []
        self._fen = None
        self.showFullScreen()
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._apply_click_through()

    def _apply_click_through(self):
        if not win32gui or not win32con:
            return
        try:
            hwnd = self.winId().__int__()
            ex = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
            ex |= win32con.WS_EX_TRANSPARENT | win32con.WS_EX_LAYERED
            win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, ex)
        except Exception:
            pass

    def show_status(self, text: str):
        self.status_text = text
        self.update()

    def render_pvs(self, pvs, fen):
        self._pvs = pvs
        self._fen = fen
        self.status_text = None
        self.update()

    def _draw_side_panel(self, p: QPainter):
        # Only in Learn mode
        if self.state.model.mode != "learn":
            return
        panel_w = 380
        rect = QRectF(self.width() - panel_w - 20, 20, panel_w, 160)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 180))
        p.drawRoundedRect(rect, 14, 14)
        p.setPen(QColor(255, 255, 255))
        p.setFont(QFont("Segoe UI", 11))
        p.drawText(rect.adjusted(14, 10, -14, 0), Qt.AlignTop | Qt.AlignLeft, "Best Line")
        if self._pvs:
            top = self._pvs[0]
            score = (
                f"+{top.eval_cp/100:.2f}"
                if top.eval_cp is not None
                else (f"# {top.mate}" if top.mate else "?")
            )
            p.drawText(
                rect.adjusted(14, 35, -14, 0),
                Qt.AlignTop | Qt.AlignLeft,
                f"{top.san}  ({score})  d{top.depth}",
            )
            pv_str = " ".join(top.pv_line[:12])
            p.setFont(QFont("Consolas", 9))
            p.drawText(rect.adjusted(14, 60, -14, -14), Qt.AlignTop | Qt.TextWordWrap, pv_str)

    def _draw_roi_grid(self, p: QPainter):
        roi = self.state.model.roi
        if not roi:
            return
        x, y, w, h = roi
        p.setPen(QPen(QColor(0, 180, 255, 220), 2))
        p.setBrush(QColor(0, 140, 255, 35))
        p.drawRoundedRect(QRectF(x, y, w, h), 8, 8)
        p.setPen(QPen(QColor(255, 255, 255, 160), 1))
        cell_w = w / 8.0
        cell_h = h / 8.0
        for i in range(1, 8):
            vx = x + i * cell_w
            p.drawLine(vx, y, vx, y + h)
            hy = y + i * cell_h
            p.drawLine(x, hy, x + w, hy)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 180))
        hud = QRectF(x, y - 34, 160, 26)
        p.drawRoundedRect(hud, 8, 8)
        p.setPen(QColor(255, 255, 255))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(hud, Qt.AlignCenter, "Board area set")

    def _draw_arrows(self, p: QPainter):
        # Only in Learn mode (Play should not show all top lines)
        if self.state.model.mode != "learn":
            return
        if not self._pvs or not self.state.model.roi:
            return
        from ..core.grid_mapper import GridMapper
        gm = GridMapper(self.state.model.roi, self.state.model.orientation)
        max_count = min(5, len(self._pvs))
        for idx, pv in enumerate(self._pvs[:max_count], start=1):
            uci = pv.uci
            if len(uci) < 4:
                continue
            (sx, sy), (tx, ty) = gm.uci_to_centers(uci)
            opacity = 220 - (idx - 1) * 35
            width = 6 - (idx - 1)
            color = QColor(80, 220, 120, max(80, opacity))
            p.setPen(QPen(color, max(2, width)))
            p.drawLine(sx, sy, tx, ty)
            ang = math.atan2(ty - sy, tx - sx)
            head_len = 16
            left = (tx - head_len * math.cos(ang - 0.5), ty - head_len * math.sin(ang - 0.5))
            right = (tx - head_len * math.cos(ang + 0.5), ty - head_len * math.sin(ang + 0.5))
            p.setBrush(color)
            p.setPen(Qt.NoPen)
            tri = QPolygonF([QPointF(tx, ty), QPointF(*left), QPointF(*right)])
            p.drawPolygon(tri)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # CLEAR accumulated alpha each frame
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.fillRect(self.rect(), Qt.transparent)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)

        self._draw_roi_grid(p)
        self._draw_arrows(p)

        if self.status_text:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 180))
            rect = QRectF(20, 20, 320, 60)
            p.drawRoundedRect(rect, 12, 12)
            p.setPen(QColor(255, 255, 255))
            p.drawText(
                rect.adjusted(12, 12, -12, -12),
                Qt.AlignLeft | Qt.AlignVCenter,
                self.status_text,
            )
        else:
            self._draw_side_panel(p)
