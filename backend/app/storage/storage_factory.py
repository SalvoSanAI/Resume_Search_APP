"""Factory per il backend di storage dei file (Strategy Pattern)."""
from functools import lru_cache

from app.config import RetrievalMode, get_settings
from app.storage.azure_storage import AzureBlobStorageBackend
from app.storage.base import StorageBackend
from app.storage.local_storage import LocalStorageBackend


@lru_cache
def get_storage_backend() -> StorageBackend:
    settings = get_settings()
    if settings.RETRIEVAL_MODE == RetrievalMode.AZURE:
        return AzureBlobStorageBackend()
    return LocalStorageBackend()
