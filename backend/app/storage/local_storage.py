"""Deposito dei file CV su una cartella locale del filesystem."""
import uuid
from pathlib import Path

from app.config import get_settings
from app.core.logging_config import get_logger
from app.storage.base import StorageBackend

logger = get_logger(__name__)


class LocalStorageBackend(StorageBackend):
    def __init__(self) -> None:
        settings = get_settings()
        self.base_dir = Path(settings.LOCAL_UPLOAD_DIR)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save(self, filename: str, content: bytes) -> str:
        safe_name = self._make_safe_unique_name(filename)
        destination = self.base_dir / safe_name
        destination.write_bytes(content)
        logger.info("File salvato localmente in %s", destination)
        return str(destination.resolve()) #resolve fornisce il percorso assoluto del file salvato

    def read(self, path_or_uri: str) -> bytes:
        return Path(path_or_uri).read_bytes()

    def _make_safe_unique_name(self, filename: str) -> str:
        stem = Path(filename).stem #return the filename without the extension
        suffix = Path(filename).suffix
        unique_id = uuid.uuid4().hex[:8]
        return f"{stem}_{unique_id}{suffix}"
