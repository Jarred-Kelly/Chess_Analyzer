from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QGroupBox, QFormLayout, QLineEdit, QFileDialog, QTextEdit
)
from PySide6.QtGui import QShortcut, QKeySequence
from PySide6.QtCore import QTimer, Qt
from ..core.app_state import AppState
from .calibration_wizard import CalibrationWizard
from .top_moves_dock import TopMovesDock

class MainWindow(QMainWindow):
    def __init__(self, state: AppState, analysis_manager, overlay_window):
        super().__init__()
        self.setWindowTitle("Chess Analyzer Overlay")
        self.state = state
        self.manager = analysis_manager
        self.overlay = overlay_window

        root = QWidget(); self.setCentralWidget(root)
        # Top Moves popup (dock)
        self.top_dock = TopMovesDock(self)
        self.addDockWidget(Qt.RightDockWidgetArea, self.top_dock)
        self.top_dock.setVisible(self.state.model.learn_show_dock and self.state.model.mode == "learn")
        # hand it to manager so it can update list
        self.manager.attach_top_moves(self.top_dock)

        layout = QVBoxLayout(root)

        # Mode toggle
        row = QHBoxLayout()
        row.addWidget(QLabel("Mode:"))
        self.mode = QComboBox(); self.mode.addItems(["learn","play"])
        self.mode.setCurrentText(self.state.model.mode)
        self.mode.currentTextChanged.connect(self.on_mode)
        row.addWidget(self.mode)
        layout.addLayout(row)

        # Engine group
        g = QGroupBox("Engine")
        f = QFormLayout(g)
        self.path_edit = QLineEdit(self.state.model.engine_path or "")
        btn_browse = QPushButton("Browse")
        btn_browse.clicked.connect(self.browse_engine)
        hb = QHBoxLayout(); hb.addWidget(self.path_edit); hb.addWidget(btn_browse)
        f.addRow("Stockfish Path:", hb)

        self.movetime = QSpinBox(); self.movetime.setRange(0,5000); self.movetime.setValue(self.state.model.movetime_ms or 300)
        self.depth = QSpinBox(); self.depth.setRange(0,60); self.depth.setValue(self.state.model.depth or 0)
        f.addRow("Movetime (ms, 0=off):", self.movetime)
        f.addRow("Depth (0=auto):", self.depth)
        layout.addWidget(g)

        # Board & Controls
        ctrl = QGroupBox("Board & Controls")
        cf = QFormLayout(ctrl)
        self.orientation = QComboBox(); self.orientation.addItems(["white-bottom","black-bottom"])
        self.orientation.setCurrentText(self.state.model.orientation)
        self.orientation.currentTextChanged.connect(self.on_orientation)
        self.drag = QComboBox(); self.drag.addItems(["drag","click"])
        self.drag.setCurrentText(self.state.model.drag_mode)
        self.drag.currentTextChanged.connect(self.on_drag_mode)
        self.my_side = QComboBox(); self.my_side.addItems(["white","black"])
        self.my_side.setCurrentText(self.state.model.my_side)
        self.my_side.currentTextChanged.connect(self.on_my_side)
        b_cal = QPushButton("Calibrate Board…"); b_cal.clicked.connect(self.calibrate)
        b_an = QPushButton("Analyze FEN…"); b_an.clicked.connect(self.analyze_fen_dialog)
        self.btn_toggle = QPushButton("Start Auto"); self.btn_toggle.setCheckable(True)
        self.btn_toggle.setChecked(self.state.model.auto_enabled)
        self.btn_toggle.toggled.connect(self.toggle_auto)
        cf.addRow("Orientation:", self.orientation)
        cf.addRow("Move style:", self.drag)
        cf.addRow("I am:", self.my_side)
        cf.addRow(b_cal, b_an)
        cf.addRow("Auto analyze:", self.btn_toggle)
        layout.addWidget(ctrl)

        # Log
        self.log = QTextEdit(); self.log.setReadOnly(True)
        layout.addWidget(self.log)

        # Timer for manager.tick()
        self.timer = QTimer(self); self.timer.timeout.connect(self.manager.tick); self.timer.start(200)

        # Shortcut to toggle auto
        QShortcut(QKeySequence("Space"), self, activated=self.btn_toggle.toggle)

        self._update_toggle_text()
        self.resize(680, 620)

    def _update_toggle_text(self):
        self.btn_toggle.setText("Stop Auto" if self.state.model.auto_enabled else "Start Auto")

    def log_msg(self, msg):
        self.log.append(msg)

    def on_mode(self, text):
        self.state.model.mode = text
        self.state.save()
        self.log_msg(f"Mode set to {text}")
        self.top_dock.setVisible(self.state.model.learn_show_dock and text == "learn")

    def on_orientation(self, text):
        self.state.model.orientation = text
        self.state.save()
        self.log_msg(f"Orientation set to {text}")

    def on_drag_mode(self, text):
        self.state.model.drag_mode = text
        self.state.save()
        self.log_msg(f"Move style set to {text}")

    def on_my_side(self, text):
        self.state.model.my_side = text
        self.state.save()
        self.log_msg(f"I am: {text}")

    def browse_engine(self):
        from PySide6.QtWidgets import QFileDialog
        path,_ = QFileDialog.getOpenFileName(self, "Select Stockfish executable", "", "Executable (*.exe);;All files (*)")
        if path:
            self.state.model.engine_path = path
            self.state.save()
            self.path_edit.setText(path)
            self.log_msg(f"Engine path set: {path}")

    def calibrate(self):
        dlg = CalibrationWizard(self.state)
        dlg.exec()

    def analyze_fen_dialog(self):
        from PySide6.QtWidgets import QInputDialog
        fen, ok = QInputDialog.getText(self, "Analyze FEN", "Enter FEN:")
        if ok and fen:
            mv = self.movetime.value()
            dp = self.depth.value()
            self.state.model.movetime_ms = mv if mv>0 else None
            self.state.model.depth = dp if dp>0 else None
            self.state.save()
            self.manager.analyze_fen(fen)
            self.log_msg(f"Analyzing FEN: {fen}")

    def toggle_auto(self, on: bool):
        self.state.model.auto_enabled = on
        self.state.save()
        self._update_toggle_text()
        self.log_msg("Auto analysis " + ("ENABLED" if on else "DISABLED"))
        if on:
            self.manager.start_auto()
        else:
            self.manager.stop_auto()
