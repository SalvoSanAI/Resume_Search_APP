"""Logging strutturato e centralizzato per tutta l'applicazione.

Scrive sempre su console (stdout). Se LOG_TO_FILE=true, aggiunge anche un
RotatingFileHandler: il file di log ruota automaticamente al superamento
di LOG_FILE_MAX_BYTES, mantenendo al massimo LOG_FILE_BACKUP_COUNT file
storici, per evitare crescita illimitata su disco (pratica enterprise
standard, adatta anche a container con filesystem effimero se il path è
montato su un volume persistente).
"""
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.config import get_settings


def configure_logging() -> None:
    settings = get_settings()

    log_format = (
        "%(asctime)s | %(levelname)-8s | %(name)s | "
        "%(message)s"
    )
    formatter = logging.Formatter(log_format)
    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]

    if settings.LOG_TO_FILE:
        log_path = Path(settings.LOG_FILE_PATH)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(
            RotatingFileHandler(
                filename=str(log_path),
                maxBytes=settings.LOG_FILE_MAX_BYTES,
                backupCount=settings.LOG_FILE_BACKUP_COUNT,
                encoding="utf-8",
            )
        )

    for handler in handlers:
        handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    # Evita handler duplicati se configure_logging() viene richiamata più volte
    # (es. reload di uvicorn, test)
    root_logger.handlers.clear()
    for handler in handlers:
        root_logger.addHandler(handler)

    # Riduce il rumore di librerie molto verbose
    for noisy in ("httpx", "azure", "urllib3", "chromadb"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    if settings.LOG_TO_FILE:
        logging.getLogger(__name__).info(
            "Logging su file abilitato: %s (rotazione a %d MB, %d backup)",
            settings.LOG_FILE_PATH,
            settings.LOG_FILE_MAX_BYTES // 1_048_576,
            settings.LOG_FILE_BACKUP_COUNT,
        )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
