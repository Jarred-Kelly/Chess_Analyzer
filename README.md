# Chess Analyzer Overlay — Ready-to-Test MVP

This build provides a **testable desktop app** with:
- Calibrated ROI selection (drag rectangle)
- **True click-through** overlay using Win32 extended styles
- Orientation selection (white-bottom / black-bottom)
- Grid mapping from squares to on-screen pixels
- **Overlay arrows** for engine PVs
- **Play Mode** automation: executes the best move on the calibrated board (drag or click-click)
- FEN input to drive analysis

> Vision (automatic board→FEN) is not included in this drop. Everything else is wired so you can test the UI/overlay/engine/automation.

## Quick Start
1. Install Python 3.11+ (Windows 10/11).
2. Install Stockfish 16+ (or place `stockfish.exe` in your project folder).
3. Create env & install deps:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Run:
   ```powershell
   python -m app
   ```
5. In the app:
   - Set **Stockfish Path** (Browse).
   - **Calibrate Board… → Select Board Area…** (drag over a board in your browser/app).
   - Set **Orientation** (white-bottom or black-bottom).
   - **Analyze FEN…** and paste a position (see samples below).
   - Toggle **Mode** between **learn** (arrows only) and **play** (the app moves the mouse to make the best move).

### Sample FENs
- Starting:
```
rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1
```
- Middlegame:
```
r1bq1rk1/ppp2ppp/2n2n2/3Pp3/2B1P3/2N2N2/PPP2PPP/R1BQ1RK1 w - - 0 8
```
- Simple endgame:
```
6k1/5ppp/8/8/8/8/5PPP/6K1 w - - 0 1
```

### Packaging
```
pyinstaller build.spec
```

— © 2025 MIT
