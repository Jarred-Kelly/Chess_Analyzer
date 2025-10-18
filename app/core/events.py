from PySide6.QtCore import QObject, Signal
class EventBus(QObject):
    fen_ready = Signal(str)
