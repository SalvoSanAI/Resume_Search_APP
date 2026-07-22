"""Factory per il backend di retrieval (Strategy Pattern).

Punto unico da cui l'applicazione ottiene il retrieval backend attivo,
determinato dalla chiave di configurazione RETRIEVAL_MODE.
"""
from functools import lru_cache

from app.config import RetrievalMode, get_settings
from app.services.retrieval.azure_search_retrieval import AzureSearchRetrievalBackend
from app.services.retrieval.base import RetrievalBackend
from app.services.retrieval.chroma_retrieval import ChromaRetrievalBackend


@lru_cache
def get_retrieval_backend() -> RetrievalBackend:
    settings = get_settings()
    if settings.RETRIEVAL_MODE == RetrievalMode.AZURE:
        return AzureSearchRetrievalBackend()
    return ChromaRetrievalBackend()
