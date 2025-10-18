from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QComboBox, QMessageBox
from ..core.app_state import AppState
from .selection_overlay import SelectionOverlay
from ..vision.board_detector import BoardDetector
from ..vision.piece_reader import PieceReader

class CalibrationWizard(QDialog):
    def __init__(self, state: AppState):
        super().__init__()
        self.state = state
        self.setWindowTitle("Board Calibration")
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)

        lay.addWidget(QLabel("1) Select the board area and choose the on-screen orientation. \n"
                             "2) (Recommended) Capture Theme while the STARTING POSITION is visible."))

        btn_select = QPushButton("Select Board Area…")
        btn_select.clicked.connect(self.select_area)
        lay.addWidget(btn_select)

        lay.addWidget(QLabel("Orientation:"))
        self.orientation = QComboBox()
        self.orientation.addItems(["white-bottom", "black-bottom"])
        self.orientation.setCurrentText(self.state.model.orientation)
        self.orientation.currentTextChanged.connect(self.on_orientation)
        lay.addWidget(self.orientation)

        btn_theme = QPushButton("Capture Theme (starting position)")
        btn_theme.clicked.connect(self.capture_theme)
        lay.addWidget(btn_theme)

        btn_full = QPushButton("Use Full Primary Screen (quick start)")
        btn_full.clicked.connect(self.use_full_screen)
        lay.addWidget(btn_full)

        close_b = QPushButton("Done")
        close_b.clicked.connect(self.accept)
        lay.addWidget(close_b)

    def on_orientation(self, text):
        self.state.model.orientation = text
        self.state.save()

    def select_area(self):
        ov = SelectionOverlay()
        if ov.exec() == QDialog.Accepted and hasattr(ov, "selected_rect"):
            r = ov.selected_rect
            self.state.model.roi = (r.x(), r.y(), r.width(), r.height())
            self.state.save()

    def use_full_screen(self):
        screen = self.screen() or self.windowHandle().screen()
        geo = screen.geometry()
        self.state.model.roi = (geo.x(), geo.y(), geo.width(), geo.height())
        self.state.save()
        self.accept()

    def capture_theme(self):
        if not self.state.model.roi:
            QMessageBox.warning(self, "Missing ROI", "Select a board area first.")
            return
        det = BoardDetector(self.state)
        frame = det.capture_roi()
        if frame is None:
            QMessageBox.warning(self, "Capture failed", "Could not capture the screen ROI.")
            return
        squares = det.slice_into_64(frame)
        squares = det.remap_for_orientation(squares, self.state.model.orientation)
        reader = PieceReader()
        reader.build_from_startpos(squares, self.state.model.orientation)
        QMessageBox.information(self, "Theme captured",
                                "Piece templates learned. Automatic FEN reading enabled.")
