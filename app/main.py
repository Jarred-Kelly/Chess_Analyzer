from loguru import logger
from PySide6.QtWidgets import QApplication
import sys

from .core.app_state import AppState
from .ui.main_window import MainWindow
from .ui.overlay_window import OverlayWindow
from .engine.analysis_manager import AnalysisManager

def main():
    logger.add("app.log", rotation="1 week")
    app = QApplication(sys.argv)
    state = AppState.load_or_default()
    overlay = OverlayWindow(state)
    manager = AnalysisManager(state, overlay)
    win = MainWindow(state, manager, overlay)
    win.show()
    overlay.show()
    sys.exit(app.exec())
