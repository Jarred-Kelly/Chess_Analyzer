from __future__ import annotations
import os, json
from typing import Dict, List, Tuple, Optional
import numpy as np, cv2

PIECES = ["P","N","B","R","Q","K","p","n","b","r","q","k"]
EMPTY = "."

APP_DIR = os.path.join(os.getenv("APPDATA", "."), "ChessOverlay")
TEMPL_PATH = os.path.join(APP_DIR, "templates_theme.npz")
META_PATH = os.path.join(APP_DIR, "templates_theme.json")

def _prep(img: np.ndarray, size: int = 40) -> np.ndarray:
    h, w = img.shape[:2]
    m = int(min(h, w) * 0.85)
    y0 = (h - m) // 2
    x0 = (w - m) // 2
    sub = img[y0:y0+m, x0:x0+m]
    g = cv2.cvtColor(sub, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4,4))
    g = clahe.apply(g)
    g = cv2.GaussianBlur(g, (3,3), 0)
    g = cv2.resize(g, (size, size), interpolation=cv2.INTER_AREA)
    g = g.astype(np.float32)
    g = (g - g.mean()) / (g.std() + 1e-6)
    n = np.linalg.norm(g)
    if n > 0:
        g = g / n
    return g

class PieceReader:
    def __init__(self):
        self.templates: Dict[str, np.ndarray] = {}
        self.bg_template: Optional[np.ndarray] = None
        self._mtime: Optional[float] = None
        self.loaded = self._load_templates()

    def _load_templates(self) -> bool:
        try:
            if os.path.exists(TEMPL_PATH):
                self._mtime = os.path.getmtime(TEMPL_PATH)
                data = np.load(TEMPL_PATH, allow_pickle=True)
                pieces = data["pieces"].item()
                self.templates = {k: v for k, v in pieces.items()}
                self.bg_template = data["bg"]
                return True
        except Exception:
            pass
        return False

    def reload_if_updated(self) -> bool:
        if not os.path.exists(TEMPL_PATH):
            return False
        mt = os.path.getmtime(TEMPL_PATH)
        if self._mtime is None or mt > self._mtime:
            return self._load_templates()
        return False

    def _save_templates(self):
        os.makedirs(APP_DIR, exist_ok=True)
        np.savez_compressed(TEMPL_PATH, pieces=self.templates, bg=self.bg_template)
        with open(META_PATH, "w", encoding="utf-8") as f:
            json.dump({"pieces": list(self.templates.keys())}, f, indent=2)
        self._mtime = os.path.getmtime(TEMPL_PATH)

    def build_from_startpos(self, squares: List[np.ndarray], orientation: str):
        def back_rank(is_white: bool) -> List[str]:
            order = ["R","N","B","Q","K","B","N","R"]
            return [x if is_white else x.lower() for x in order]

        labels = [EMPTY] * 64
        labels[0:8] = back_rank(is_white=False)
        labels[8:16] = list("pppppppp")
        labels[48:56] = list("PPPPPPPP")
        labels[56:64] = back_rank(is_white=True)

        feats: Dict[str, List[np.ndarray]] = {k: [] for k in PIECES}
        empties: List[np.ndarray] = []
        for idx, lab in enumerate(labels):
            feat = _prep(squares[idx])
            if lab == EMPTY:
                empties.append(feat)
            else:
                feats[lab].append(feat)

        templates = {}
        for k in PIECES:
            if feats[k]:
                templates[k] = np.mean(np.stack(feats[k], axis=0), axis=0)
        bg = np.mean(np.stack(empties, axis=0), axis=0) if empties else None

        self.templates = templates
        self.bg_template = bg
        self._save_templates()

    def classify_square(self, crop: np.ndarray) -> Tuple[str, float]:
        if not self.templates:
            return EMPTY, 0.0
        f = _prep(crop)
        bg_score = (f * self.bg_template).sum() if self.bg_template is not None else -1e9
        best_piece, best_score = EMPTY, bg_score
        for p, t in self.templates.items():
            s = float((f * t).sum())
            if s > best_score:
                best_piece, best_score = p, s
        if self.bg_template is not None and (best_score - bg_score) < 0.15:
            return EMPTY, best_score - bg_score
        return best_piece, best_score

    def squares_to_fen(self, squares: List[np.ndarray]) -> Tuple[str, float, List[str]]:
        pieces: List[str] = []
        scores: List[float] = []
        for sq in squares:
            lab, sc = self.classify_square(sq)
            pieces.append(lab)
            scores.append(sc)
        fen_ranks = []
        for r in range(8):
            row = pieces[r*8:(r+1)*8]
            out = ""
            empty_run = 0
            for c in row:
                if c == ".":
                    empty_run += 1
                else:
                    if empty_run:
                        out += str(empty_run)
                        empty_run = 0
                    out += c
            if empty_run:
                out += str(empty_run)
            fen_ranks.append(out)
        fen = "/".join(fen_ranks) + " w - - 0 1"
        conf = float(np.mean(scores)) if scores else 0.0
        return fen, conf, pieces
