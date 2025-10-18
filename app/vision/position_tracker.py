import numpy as np
import cv2

class PositionTracker:
    def __init__(self, history=5, thresh=6):
        self.history = []
        self.maxlen = history
        self.thresh = thresh

    def _dhash(self, frame):
        g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        g = cv2.resize(g, (9,8))
        diff = g[:,1:] > g[:,:-1]
        return diff.flatten()

    def stable(self, frame) -> bool:
        h = self._dhash(frame)
        self.history.append(h)
        if len(self.history) > self.maxlen:
            self.history.pop(0)
        if len(self.history) < self.maxlen:
            return False
        ref = self.history[-2]
        d = np.count_nonzero(self.history[-1] ^ ref)
        return d <= self.thresh
