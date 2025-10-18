import subprocess, threading, queue, shutil, re, os, sys
from dataclasses import dataclass
import chess

@dataclass
class PV:
    multipv: int
    uci: str
    san: str
    eval_cp: int | None
    mate: int | None
    depth: int
    nodes: int | None
    nps: int | None
    pv_line: list[str]

class StockfishClient:
    INFO_RE = re.compile(
        r"info .*?depth (?P<depth>\d+).*?(?:multipv (?P<multipv>\d+))?.*?score (?:(cp (?P<cp>-?\d+))|(mate (?P<mate>-?\d+))).*?pv (?P<pv>.+)$"
    )
    NODES_RE = re.compile(r"nodes (\d+)")
    NPS_RE = re.compile(r"nps (\d+)")

    def __init__(self, path: str | None, threads: int = 4, hash_mb: int = 256):
        self.path = path or shutil.which("stockfish")
        if not self.path:
            local = os.path.join(os.path.dirname(sys.argv[0]), "stockfish.exe")
            if os.path.exists(local):
                self.path = local
        if not self.path:
            raise RuntimeError("Stockfish not found. Set path in settings.")
        self.proc = subprocess.Popen([self.path], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.out_q: queue.Queue[str] = queue.Queue()
        self.t = threading.Thread(target=self._reader, daemon=True)
        self.t.start()
        self._send("uci")
        self._wait_for("uciok")
        self._send(f"setoption name Threads value {threads}")
        self._send(f"setoption name Hash value {hash_mb}")

    def _reader(self):
        for line in self.proc.stdout:
            self.out_q.put(line.rstrip())

    def _send(self, cmd: str):
        assert self.proc.stdin
        self.proc.stdin.write(cmd + "\n")
        self.proc.stdin.flush()

    def _wait_for(self, token: str):
        while True:
            if token in self.out_q.get():
                return

    def analyze(self, fen: str, multipv: int = 5, movetime_ms: int | None = 500, depth: int | None = None) -> list[PV]:
        # Order matters for reliable MultiPV output
        self._send("ucinewgame")
        self._send(f"setoption name MultiPV value {multipv}")
        self._send(f"position fen {fen}")
        go = f"go movetime {movetime_ms}" if movetime_ms else f"go depth {depth or 15}"
        self._send(go)

        pvs: dict[int, PV] = {}
        board = chess.Board(fen)

        while True:
            line = self.out_q.get()
            if line.startswith("info ") and " pv " in line:
                m = self.INFO_RE.search(line)
                if m:
                    d = int(m.group("depth"))
                    mpv = int(m.group("multipv") or 1)
                    if mpv < 1 or mpv > multipv:
                        continue
                    cp = m.group("cp")
                    mate = m.group("mate")
                    cp = int(cp) if cp else None
                    mate = int(mate) if mate else None
                    pv_moves = m.group("pv").strip().split()
                    try:
                        b2 = board.copy()
                        san = b2.san(chess.Move.from_uci(pv_moves[0]))
                    except Exception:
                        san = pv_moves[0]
                    nodes = None
                    nps = None
                    n = self.NODES_RE.search(line)
                    if n: nodes = int(n.group(1))
                    s = self.NPS_RE.search(line)
                    if s: nps = int(s.group(1))
                    pvs[mpv] = PV(multipv=mpv, uci=pv_moves[0], san=san, eval_cp=cp, mate=mate, depth=d, nodes=nodes, nps=nps, pv_line=pv_moves)
            if line.startswith("bestmove"):
                break

        # Return in 1..multipv order, only entries present
        return [pvs[i] for i in range(1, multipv + 1) if i in pvs]
