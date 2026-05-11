import logging

from PyQt6.QtCore import QObject, pyqtSignal


class QtLogEmitter(QObject):
    message_emitted = pyqtSignal(str, str)


class QtLogHandler(logging.Handler):
    def __init__(self, emitter: QtLogEmitter) -> None:
        super().__init__()
        self.emitter = emitter
        self.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            self.emitter.message_emitted.emit(record.levelname, message)
        except Exception:
            self.handleError(record)
