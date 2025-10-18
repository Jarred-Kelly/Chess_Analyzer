from loguru import logger
from typing import Optional
from PySide6.QtCore import QTimer
import random

from ..core.app_state import AppState
from .stockfish_client import StockfishClient
from ..ui.overlay_window import OverlayWindow
from ..core.grid_mapper import GridMapper
from ..input.mouse_controller import MouseController
from .auto_worker import AutoWorker


class AnalysisManager:
    def __init__(self, state: AppState, overlay: OverlayWindow):
        self.state = state
        self.overlay = overlay
        self.engine: Optional[StockfishClient] = None   # manual Analyze FEN only
        self.mouse = MouseController(mode=self.state.model.drag_mode)
        self.worker: Optional[AutoWorker] = None

        self._pending_timer: QTimer | None = None
        self._pending_fen: str | None = None
        self._pending_uci: str | None = None

        self._top_moves_dock = None
        self._last_shown_fen_learn: str | None = None  # prevent flicker/cycling

        self._ensure_engine()  # for manual Analyze FEN

    # --------- UI plumbing ----------
    def attach_top_moves(self, dock_widget):
        self._top_moves_dock = dock_widget

    # ---------- Engine ----------
    def _ensure_engine(self):
        try:
            self.engine = StockfishClient(self.state.model.engine_path)
        except Exception as e:
            logger.warning(f"Engine unavailable: {e}")
            self.engine = None

    # ---------- Auto control ----------
    def start_auto(self):
        if self.worker and self.worker.isRunning():
            return
        if not self.state.model.roi:
            self.overlay.show_status("Select board area…")
            return
        self.worker = AutoWorker(
            engine_path=self.state.model.engine_path,
            roi=self.state.model.roi,
            orientation=self.state.model.orientation,
            mode=self.state.model.mode,
            movetime_ms=self.state.model.movetime_ms,
            depth=self.state.model.depth,
            multipv_learn=5,                # Always collect 5 for Learn display
            multipv_play=3,                 # Always collect 3 for Play choice
            drag_mode=self.state.model.drag_mode,
            my_side=self.state.model.my_side,
        )
        self.worker.status.connect(self.overlay.show_status)
        self.worker.pvs_ready.connect(self._on_pvs_ready)
        self.worker.error.connect(self._on_worker_error)
        self.worker.start()

    def stop_auto(self):
        if self.worker:
            try:
                self.worker.status.disconnect(self.overlay.show_status)
                self.worker.pvs_ready.disconnect(self._on_pvs_ready)
                self.worker.error.disconnect(self._on_worker_error)
            except Exception:
                pass
            self.worker.stop()
            self.worker.wait(2000)
            self.worker = None
        self._cancel_pending()
        self.overlay.show_status("Idle (Auto off)")

    # ---------- Manual analyze ----------
    def analyze_fen(self, fen: str):
        if not self.engine:
            self._ensure_engine()
            if not self.engine:
                self.overlay.show_status("Stockfish not configured")
                return
        mpv = 5 if self.state.model.mode == "learn" else 3
        pvs = self.engine.analyze(
            fen=fen,
            multipv=mpv,
            movetime_ms=self.state.model.movetime_ms,
            depth=self.state.model.depth,
        )
        if self.state.model.mode == "learn":
            self._render_learn_once_per_fen(pvs, fen)
        else:
            sel_uci = self._choose_move_uci(pvs, top_n=3)
            self._schedule_move(sel_uci, fen)

    # ---------- Helpers ----------
    def _cancel_pending(self):
        if self._pending_timer:
            self._pending_timer.stop()
            self._pending_timer.deleteLater()
            self._pending_timer = None
        self._pending_fen = None
        self._pending_uci = None

    def _is_my_turn(self, fen: str) -> bool:
        my = 'w' if self.state.model.my_side == 'white' else 'b'
        return (" w " in fen and my == 'w') or (" b " in fen and my == 'b')

    def _random_delay_s(self) -> float:
        # Per your spec: 2..10 seconds
        return random.uniform(2.0, 10.0)

    def _choose_move_uci(self, pvs, top_n: int) -> Optional[str]:
        if not pvs:
            return None
        pool = [pv for pv in pvs[:max(1, top_n)] if pv.uci]
        # Prefer forced mates if present
        mates = [pv for pv in pool if pv.mate is not None and pv.mate > 0]
        if mates:
            return random.choice(mates).uci
        return random.choice(pool).uci if pool else None

    def _schedule_move(self, selected_uci: Optional[str], fen: str):
        if not selected_uci:
            return
        if not self._is_my_turn(fen):
            return

        self._cancel_pending()
        self._pending_fen = fen
        self._pending_uci = selected_uci

        delay_s = self._random_delay_s()
        self._pending_timer = QTimer(self.overlay)
        self._pending_timer.setSingleShot(True)

        def do_move():
            if self._pending_fen != fen or self._pending_uci != selected_uci:
                return
            if not self.state.model.roi:
                return
            gm = GridMapper(self.state.model.roi, self.state.model.orientation)
            src, dst = gm.uci_to_centers(selected_uci)
            self.mouse.move_drag(src, dst)

        self._pending_timer.timeout.connect(do_move)
        self._pending_timer.start(int(delay_s * 1000))

    def _render_learn_once_per_fen(self, pvs, fen: str):
        """Show all 5 at once and keep them until FEN changes."""
        if fen == self._last_shown_fen_learn:
            return
        self._last_shown_fen_learn = fen
        self.overlay.render_pvs(pvs, fen)
        if self._top_moves_dock:
            self._top_moves_dock.update_list(pvs, fen, max_items=5)

    # ---------- Worker callbacks ----------
    def _on_pvs_ready(self, pvs, fen: str):
        if self.state.model.mode == "learn":
            self._render_learn_once_per_fen(pvs, fen)
        else:
            sel_uci = self._choose_move_uci(pvs, top_n=3)
            self._schedule_move(sel_uci, fen)

    def _on_worker_error(self, msg: str):
        logger.error(f"Auto worker error: {msg}")
        self.overlay.show_status("Error in loop — see log")

    # ---------- UI tick ----------
    def tick(self):
        self.overlay.update()
