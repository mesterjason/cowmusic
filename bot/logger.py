import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from datetime import datetime


LOG_DIR = "data/logs/"


def _ensure_log_dir():
    if not os.path.exists(LOG_DIR):
        try:
            os.makedirs(LOG_DIR, exist_ok=True)
        except OSError:
            pass


def _create_file_handler(filename: str, level: int = logging.DEBUG):
    _ensure_log_dir()
    path = os.path.join(LOG_DIR, filename)
    try:
        handler = RotatingFileHandler(
            path, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
        )
        handler.setLevel(level)
        return handler
    except (OSError, PermissionError):
        return None


class MusicLogger:
    _instances = {}

    def __new__(cls, name="CowMusic"):
        if name not in cls._instances:
            instance = super().__new__(cls)
            instance._initialized = False
            cls._instances[name] = instance
        return cls._instances[name]

    def __init__(self, name="CowMusic"):
        if self._initialized:
            return
        self._initialized = True
        self.name = name

        detail_fmt = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        standard_fmt = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        self._loggers = {}

        loggers_config = {
            "CowMusic": ("cowmusic.log", standard_fmt, logging.INFO),
            "music": ("music.log", detail_fmt, logging.DEBUG),
            "error": ("error.log", detail_fmt, logging.WARNING),
            "voice": ("voice.log", detail_fmt, logging.DEBUG),
            "announce": ("announce.log", detail_fmt, logging.INFO),
        }

        console = logging.StreamHandler(sys.stdout)
        console.setLevel(logging.INFO)
        console.setFormatter(standard_fmt)

        for log_name, (filename, fmt, level) in loggers_config.items():
            logger = logging.getLogger(log_name)
            logger.setLevel(logging.DEBUG)
            logger.handlers.clear()
            logger.addHandler(console)

            fh = _create_file_handler(filename, level)
            if fh:
                fh.setFormatter(fmt)
                logger.addHandler(fh)

            self._loggers[log_name] = logger

        self.start_time = datetime.now()

    def _log(self, log_name: str, level: str, message: str, **extra):
        logger = self._loggers.get(log_name, self._loggers.get("CowMusic"))
        if not logger:
            return
        extra_str = f" | {extra}" if extra else ""
        msg = f"{message}{extra_str}"
        getattr(logger, level, logger.info)(msg)

    def music(self, level: str, message: str, **extra):
        self._log("music", level, message, **extra)

    def voice(self, level: str, message: str, **extra):
        self._log("voice", level, message, **extra)

    def announce(self, level: str, message: str, **extra):
        self._log("announce", level, message, **extra)

    def error(self, message: str, **extra):
        self._log("error", "error", message, **extra)
        self._log("CowMusic", "error", message, **extra)

    def info(self, message: str, **extra):
        self._log("CowMusic", "info", message, **extra)

    def warning(self, message: str, **extra):
        self._log("CowMusic", "warning", message, **extra)

    def critical(self, message: str, **extra):
        self._log("CowMusic", "critical", message, **extra)
        self._log("error", "critical", message, **extra)

    def exception(self, message: str, **extra):
        self._log("error", "exception", message, **extra)

    def get_uptime(self):
        delta = datetime.now() - self.start_time
        days = delta.days
        hours, remainder = divmod(delta.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        parts = []
        if days:
            parts.append(f"{days}d")
        if hours:
            parts.append(f"{hours}h")
        if minutes:
            parts.append(f"{minutes}m")
        parts.append(f"{seconds}s")
        return " ".join(parts)


logger = MusicLogger()
