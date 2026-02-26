import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
try:
    from PySide6.QtCore import QObject, Signal
except ImportError:
    from PyQt5.QtCore import QObject, pyqtSignal as Signal


class LogManager(QObject):
    log_signal = Signal(str, str)
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        super().__init__()
        self._initialized = True
        self._setup_logger()

    def _setup_logger(self):
        self.logger = logging.getLogger("FileTool")
        self.logger.setLevel(logging.DEBUG)
        self.logger.handlers.clear()

        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )

        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)

    def debug(self, message: str):
        self.logger.debug(message)
        time_str = datetime.now().strftime("%H:%M:%S")
        self.log_signal.emit(time_str, f"🔍 {message}")

    def info(self, message: str):
        self.logger.info(message)
        time_str = datetime.now().strftime("%H:%M:%S")
        self.log_signal.emit(time_str, f"ℹ️ {message}")

    def warning(self, message: str):
        self.logger.warning(message)
        time_str = datetime.now().strftime("%H:%M:%S")
        self.log_signal.emit(time_str, f"⚠️ {message}")

    def error(self, message: str):
        self.logger.error(message)
        time_str = datetime.now().strftime("%H:%M:%S")
        self.log_signal.emit(time_str, f"❌ {message}")

    def success(self, message: str):
        self.logger.info(message)
        time_str = datetime.now().strftime("%H:%M:%S")
        self.log_signal.emit(time_str, f"✅ {message}")
