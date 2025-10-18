from PySide6.QtWidgets import QDockWidget, QWidget, QVBoxLayout, QListWidget, QListWidgetItem, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt

class TopMovesDock(QDockWidget):
    def __init__(self, parent=None):
        super().__init__("Top Moves", parent)
        self.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)

        w = QWidget()
        self.setWidget(w)
        lay = QVBoxLayout(w)

        self.list = QListWidget()
        lay.addWidget(self.list)

        btns = QHBoxLayout()
        self.btn_copy = QPushButton("Copy PVs")
        self.btn_copy.clicked.connect(self.copy_pvs)
        btns.addWidget(self.btn_copy)
        lay.addLayout(btns)

        self._last_pvs = []
        self._last_fen = None

    def update_list(self, pvs, fen: str, max_items: int = 5):
        self._last_pvs = pvs
        self._last_fen = fen
        self.list.clear()
        for i, pv in enumerate(pvs[:max_items], start=1):
            score = f"+{pv.eval_cp/100:.2f}" if pv.eval_cp is not None else (f"# {pv.mate}" if pv.mate else "?")
            text = f"{i}. {pv.san}  ({score})  d{pv.depth}"
            item = QListWidgetItem(text)
            item.setToolTip(" ".join(pv.pv_line[:20]))
            self.list.addItem(item)

    def copy_pvs(self):
        if not self._last_pvs:
            return
        lines = []
        for i, pv in enumerate(self._last_pvs, start=1):
            score = f"+{pv.eval_cp/100:.2f}" if pv.eval_cp is not None else (f"# {pv.mate}" if pv.mate else "?")
            lines.append(f"{i}. {pv.san}  ({score}) d{pv.depth} :: {' '.join(pv.pv_line)}")
        text = "\n".join(lines)
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(text)
