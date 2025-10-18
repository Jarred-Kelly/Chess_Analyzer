import time
from typing import Tuple
try:
    import pyautogui
    pyautogui.FAILSAFE = True
except Exception:
    pyautogui = None

class MouseController:
    def __init__(self, mode: str = "drag"):
        self.mode = mode

    def move_drag(self, src: Tuple[int,int], dst: Tuple[int,int], delays=(0.05,0.05,0.01)):
        if not pyautogui:
            return
        before, after, between = delays
        def to_s(v): return v/1000 if v > 1.5 else v
        time.sleep(to_s(before))
        pyautogui.moveTo(*src)
        if self.mode == "drag":
            pyautogui.mouseDown()
            time.sleep(to_s(between))
            pyautogui.moveTo(*dst)
            pyautogui.mouseUp()
        else:
            pyautogui.click(*src)
            time.sleep(to_s(between))
            pyautogui.click(*dst)
        time.sleep(to_s(after))
