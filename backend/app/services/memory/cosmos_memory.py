"""Backend di memoria B: long memory, persistente su Azure Cosmos DB.

Usa `CosmosDBChatMessageHistory` del pacchetto `langchain-azure-cosmosdb`
(l'integrazione ufficialmente mantenuta per Cosmos DB, a differenza della
vecchia classe in `langchain_community` ormai legacy). Ogni sessione è
partizionata per `session_id`: la conversazione sopravvive al riavvio del
servizio ed è condivisibile tra più istanze dell'app (scenario enterprise /
multi-replica).
"""
from langchain_azure_cosmosdb import CosmosDBChatMessageHistory
from langchain_core.chat_history import BaseChatMessageHistory

from app.config import get_settings
from app.core.exceptions import ConfigurationError
from app.core.logging_config import get_logger
from app.services.memory.base import MemoryBackend

logger = get_logger(__name__)


class CosmosMemoryBackend(MemoryBackend):
    def __init__(self) -> None:
        settings = get_settings()

        if not all([settings.COSMOS_ENDPOINT, settings.COSMOS_KEY]):
            raise ConfigurationError(
                "COSMOS_ENDPOINT e COSMOS_KEY sono richieste per MEMORY_MODE=cosmos."
            )

        self._settings = settings
        logger.info(
            "Backend memoria Cosmos configurato (db=%s, container=%s)",
            settings.COSMOS_DATABASE_NAME,
            settings.COSMOS_CONTAINER_NAME,
        )

    def get_history(self, session_id: str) -> BaseChatMessageHistory:
        history = CosmosDBChatMessageHistory(
            cosmos_endpoint=self._settings.COSMOS_ENDPOINT,
            cosmos_database=self._settings.COSMOS_DATABASE_NAME,
            cosmos_container=self._settings.COSMOS_CONTAINER_NAME,
            credential=self._settings.COSMOS_KEY,
            session_id=session_id,
            # Non tracciamo utenti distinti: usiamo session_id anche come user_id.
            user_id=session_id,
            ttl=3600,  # 1 ora di scadenza per i messaggi (ma la conversazione sopravvive al riavvio)
        )
        # Crea database/container se non esistono e apre la connessione.
        history.prepare_cosmos()
        return history