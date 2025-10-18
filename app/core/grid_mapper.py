from typing import Tuple

FILES = "abcdefgh"
RANKS = "12345678"

class GridMapper:
    def __init__(self, roi: Tuple[int,int,int,int], orientation: str):
        self.x, self.y, self.w, self.h = roi
        self.orientation = orientation
        self.cell_w = self.w / 8.0
        self.cell_h = self.h / 8.0

    def square_center(self, sq: str) -> Tuple[int,int]:
        file = FILES.index(sq[0])
        rank = RANKS.index(sq[1])
        if self.orientation == "white-bottom":
            col = file
            row = 7 - rank
        else:
            col = 7 - file
            row = rank
        cx = int(self.x + col * self.cell_w + self.cell_w/2)
        cy = int(self.y + row * self.cell_h + self.cell_h/2)
        return cx, cy

    def uci_to_centers(self, uci: str) -> Tuple[Tuple[int,int], Tuple[int,int]]:
        src = uci[0:2]
        dst = uci[2:4]
        return self.square_center(src), self.square_center(dst)
