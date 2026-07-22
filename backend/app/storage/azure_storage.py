"""Deposito dei file CV su un container Azure Blob Storage."""
import uuid
from pathlib import Path

from app.config import get_settings
from app.core.exceptions import ConfigurationError
from app.core.logging_config import get_logger
from app.storage.base import StorageBackend

logger = get_logger(__name__)


class AzureBlobStorageBackend(StorageBackend):
    def __init__(self) -> None:
        settings = get_settings()

        if not settings.AZURE_STORAGE_CONNECTION_STRING:
            raise ConfigurationError(
                "AZURE_STORAGE_CONNECTION_STRING non configurata: necessaria per RETRIEVAL_MODE=azure."
            )

        from azure.storage.blob import BlobServiceClient

        self._container_name = settings.AZURE_STORAGE_CONTAINER_NAME
        self._service_client = BlobServiceClient.from_connection_string(
            settings.AZURE_STORAGE_CONNECTION_STRING
        )
        self._container_client = self._service_client.get_container_client(self._container_name)

        if not self._container_client.exists():
            self._container_client.create_container()
            logger.info("Creato container Azure Storage '%s'", self._container_name)

    def save(self, filename: str, content: bytes) -> str:
        stem = Path(filename).stem
        suffix = Path(filename).suffix
        blob_name = f"{stem}_{uuid.uuid4().hex[:8]}{suffix}"

        blob_client = self._container_client.get_blob_client(blob_name)
        blob_client.upload_blob(content, overwrite=True)

        logger.info("File caricato su Azure Blob Storage: %s", blob_client.url)
        return blob_client.url

    def read(self, path_or_uri: str) -> bytes:
        blob_name = path_or_uri.rstrip("/").split("/")[-1]
        blob_client = self._container_client.get_blob_client(blob_name)
        return blob_client.download_blob().readall()
