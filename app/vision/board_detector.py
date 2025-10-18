from typing import Optional, List
import numpy as np
import mss
from ..core.app_state import AppState

class BoardDetector:
    def __init__(self, state: AppState):
        self.state = state
        self.sct = None  # lazy init

    def _ensure_mss(self):
        if self.sct is None:
            self.sct = mss.mss()

    def capture_roi(self) -> Optional[np.ndarray]:
        if not self.state.model.roi:
            return None
        self._ensure_mss()
        x, y, w, h = self.state.model.roi
        img = np.asarray(self.sct.grab({'left': x, 'top': y, 'width': w, 'height': h}))[:, :, :3]
        return img

    def slice_into_64(self, frame: np.ndarray) -> List[np.ndarray]:
        H, W = frame.shape[:2]
        cell_w = W / 8.0
        cell_h = H / 8.0
        squares = []
        for row in range(8):
            for col in range(8):
                x0 = int(col * cell_w); y0 = int(row * cell_h)
                x1 = int((col + 1) * cell_w); y1 = int((row + 1) * cell_h)
                squares.append(frame[y0:y1, x0:x1])
        return squares

    def remap_for_orientation(self, squares: List[np.ndarray], orientation: str) -> List[np.ndarray]:
        if orientation == "white-bottom":
            return squares
        out = []
        for r in range(8):
            src_r = 7 - r
            for c in range(8):
                out.append(squares[src_r * 8 + c])
        return out
