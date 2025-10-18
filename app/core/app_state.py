from pydantic import BaseModel
from typing import Optional, Tuple
import os, json

APP_DIR = os.path.join(os.getenv("APPDATA", "."), "ChessOverlay")
os.makedirs(APP_DIR, exist_ok=True)
PROFILE_PATH = os.path.join(APP_DIR, "profiles.json")

class AppStateModel(BaseModel):
    theme: str = "dark"
    engine_path: Optional[str] = None
    movetime_ms: int | None = 300
    depth: int | None = None
    multipv_learn: int = 5
    multipv_play: int = 10
    mode: str = "learn"  # "learn" or "play"
    roi: Tuple[int,int,int,int] | None = None
    orientation: str = "white-bottom"  # or "black-bottom"
    arrow_count_learn: int = 5
    arrow_count_play: int = 10
    drag_mode: str = "drag"  # or "click"
    auto_enabled: bool = False
    my_side: str = "white"  # "white" or "black"

    # NEW — Play policy
    play_top_n: int = 5                 # choose randomly among top N
    play_delay_min_s: float = 2.0       # random delay lower bound
    play_delay_max_s: float = 15.0      # random delay upper bound
    play_randomize: bool = True         # if False, pick best (index 0)

    # NEW — Learn UI
    learn_show_dock: bool = True

class AppState:
    def __init__(self, model: AppStateModel):
        self.model = model

    @classmethod
    def load_or_default(cls):
        if os.path.exists(PROFILE_PATH):
            with open(PROFILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls(AppStateModel(**data))
        return cls(AppStateModel())

    def save(self):
        with open(PROFILE_PATH, "w", encoding="utf-8") as f:
            json.dump(self.model.model_dump(), f, indent=2)
