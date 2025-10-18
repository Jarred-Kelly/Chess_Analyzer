# --- replace the whole file with this version (keeps your imports/classes) ---
from __future__ import annotations
from PySide6.QtCore import QThread, Signal
from typing import Optional, Tuple, List
from loguru import logger
import time
from collections import deque

from ..vision.board_detector import BoardDetector as _BD
from ..vision.position_tracker import PositionTracker
from ..vision.piece_reader import PieceReader
from .stockfish_client import StockfishClient

def _infer_side_to_move(prev: list[str] | None, curr: list[str]) -> str:
    if not prev:
        return "w"
    gone, appeared = [], []
    for i in range(64):
        if prev[i] != curr[i]:
            if prev[i] != "." and curr[i] == ".": gone.append(prev[i])
            if prev[i] == "." and curr[i] != ".": appeared.append(curr[i])
    moved = appeared[0] if appeared else (gone[0] if gone else None)
    if not moved:
        return "w"
    return "w" if moved.isupper() else "b"

class BoardDetectorStub(_BD):
    def __init__(self, roi):
        class FakeState: pass
        fs = FakeState()
        fs.model = type("M", (), {"roi": roi})()
        super().__init__(fs)

class AutoWorker(QThread):
    status = Signal(str)
    pvs_ready = Signal(object, str)
    error = Signal(str)

    def __init__(self, engine_path: Optional[str], roi: Tuple[int,int,int,int],
                 orientation: str, mode: str, movetime_ms: Optional[int],
                 depth: Optional[int], multipv_learn: int, multipv_play: int,
                 drag_mode: str, my_side: str):
        super().__init__()
        self._engine_path = engine_path
        self._roi = roi
        self._orientation = orientation
        self._mode = mode
        self._movetime_ms = movetime_ms
        self._depth = depth
        self._mpv_learn = multipv_learn
        self._mpv_play = multipv_play
        self._drag_mode = drag_mode
        self._my_side = 'w' if (my_side == 'white') else 'b'

        self._running = True
        self._last_fen: Optional[str] = None
        self._last_pieces: Optional[List[str]] = None

        # NEW: FEN debounce/hold
        self._fen_candidate: Optional[str] = None
        self._fen_same_count: int = 0
        self._fen_confirm_needed: int = 1
        self._hold_display_until_change: bool = False

        self.detector = BoardDetectorStub(roi)
        self.tracker = PositionTracker(history=5, thresh=6)
        self.reader = PieceReader()
        self.engine: Optional[StockfishClient] = None

    def stop(self):
        self._running = False

    def _ensure_engine(self):
        if self.engine is None:
            self.engine = StockfishClient(self._engine_path)

    def run(self):
        try:
            self._ensure_engine()
        except Exception as e:
            logger.exception("Engine init failed")
            self.error.emit(f"Engine error: {e}")
            return

        stable_needed = 6
        stable_count = 0

        while self._running:
            try:
                frame = self.detector.capture_roi()
                if frame is None:
                    self._hold_display_until_change = False
                    self.status.emit("Cannot capture ROI")
                    time.sleep(0.2)
                    continue

                if (not self.reader.templates) and (not self.reader.reload_if_updated()):
                    self._hold_display_until_change = False
                    self.status.emit("Capture theme in Calibration…")
                    time.sleep(0.2)
                    continue

                # Stability
                if self.tracker.stable(frame):
                    stable_count += 1
                else:
                    stable_count = 0
                    self._hold_display_until_change = False
                    self.status.emit("Waiting for board to settle…")
                    time.sleep(0.15)
                    continue

                if stable_count < stable_needed:
                    self._hold_display_until_change = False
                    self.status.emit("Waiting for board to settle…")
                    time.sleep(0.12)
                    continue

                # Read FEN
                squares = self.detector.slice_into_64(frame)
                squares = self.detector.remap_for_orientation(squares, self._orientation)
                fen_raw, conf, pieces = self.reader.squares_to_fen(squares)
                if conf < 0.08:
                    self._hold_display_until_change = False
                    self.status.emit("Low confidence — rescanning…")
                    time.sleep(0.12)
                    continue

                side_to_move = _infer_side_to_move(self._last_pieces, pieces)
                self._last_pieces = pieces
                fen = fen_raw.replace(" w - - ", f" {side_to_move} - - ", 1)

                # Debounce identical FEN reads to avoid flicker
                if fen == self._fen_candidate:
                    self._fen_same_count += 1
                else:
                    self._fen_candidate = fen
                    self._fen_same_count = 1

                # If position hasn't changed and we've already presented it, keep quiet
                if fen == self._last_fen:
                    if self._hold_display_until_change:
                        time.sleep(0.06)
                        continue
                    # otherwise we fall through and may show a short status (but we won't)
                    time.sleep(0.06)
                    continue

                # Only accept as "new" when we saw same FEN enough times
                if self._fen_same_count < self._fen_confirm_needed:
                    time.sleep(0.05)
                    continue

                # New confirmed FEN → analyze once, present, then hold until it changes
                self._last_fen = fen
                self._hold_display_until_change = False
                self.status.emit("Analyzing…")
                mpv = self._mpv_learn if self._mode == "learn" else self._mpv_play
                pvs = self.engine.analyze(fen=fen, multipv=mpv,
                                          movetime_ms=self._movetime_ms,
                                          depth=self._depth)
                self.pvs_ready.emit(pvs, fen)
                # From now on, keep the display fixed until a different FEN arrives
                self._hold_display_until_change = True

            except Exception as e:
                logger.exception("Auto worker loop error")
                self._hold_display_until_change = False
                self.error.emit(str(e))
                time.sleep(0.2)
