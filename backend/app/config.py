"""
Configurazione centrale dell'applicazione.

Tutte le impostazioni sono lette da variabili d'ambiente (o da un file .env)
tramite pydantic-settings. Questo è il punto UNICO da cui dipendono le
"chiavi di configurazione" richieste dal progetto:

    RETRIEVAL_MODE = "local" | "azure"
    MEMORY_MODE    = "ram"   | "cosmos"

In questo modo il resto del codice non deve mai controllare "se siamo in
Azure o no": dipende sempre da un'interfaccia astratta, e la factory sceglie
l'implementazione concreta in base a queste chiavi (Strategy Pattern).
"""
from enum import Enum
from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class RetrievalMode(str, Enum):
    LOCAL = "local"   # ChromaDB locale + filesystem locale
    AZURE = "azure"   # Azure AI Search + Azure Blob Storage


class MemoryMode(str, Enum):
    RAM = "ram"        # Memoria in RAM (langchain, non persistente)
    COSMOS = "cosmos"  # Cosmos DB (persistente, multi-sessione)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---------------------------------------------------------------- App
    APP_NAME: str = "Resume Search by Keywords"
    APP_ENV: str = "development"  # development | production
    LOG_LEVEL: str = "INFO"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: List[str] = ["*"]

    # ------------------------------------------------------------- Logging
    LOG_TO_FILE: bool = False
    LOG_FILE_PATH: str = "./logs/app.log"
    LOG_FILE_MAX_BYTES: int = 10_485_760  # 10 MB per file prima della rotazione
    LOG_FILE_BACKUP_COUNT: int = 5        # numero di file ruotati mantenuti

    # ----------------------------------------------------------- Chiavi
    RETRIEVAL_MODE: RetrievalMode = RetrievalMode.LOCAL
    MEMORY_MODE: MemoryMode = MemoryMode.RAM

    # ------------------------------------------------------------- Upload
    ALLOWED_EXTENSIONS: List[str] = [".pdf", ".docx"]
    MAX_UPLOAD_SIZE_MB: int = 15

    # ------------------------------------------------------- LLM / Azure OpenAI
    # Il provider LLM è esclusivamente Azure OpenAI (langchain_openai.AzureChatOpenAI /
    # AzureOpenAIEmbeddings), coerente con il resto dello stack Azure (AI Search,
    # Blob Storage, Cosmos DB). Supporta sia autenticazione via API key sia via
    # Microsoft Entra ID (raccomandata per ambienti enterprise), tramite
    # AZURE_OPENAI_USE_ENTRA_ID.
    AZURE_OPENAI_API_KEY: Optional[str] = None
    AZURE_OPENAI_ENDPOINT: Optional[str] = None
    AZURE_OPENAI_API_VERSION: str = "2024-08-01-preview"
    AZURE_OPENAI_CHAT_DEPLOYMENT: Optional[str] = None
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT: Optional[str] = None
    AZURE_OPENAI_USE_ENTRA_ID: bool = False

    # ------------------------------------------------------- Retrieval A
    CHROMA_PERSIST_DIR: str = "./data/chroma_db"
    CHROMA_COLLECTION_NAME: str = "resumes"
    LOCAL_UPLOAD_DIR: str = "./data/uploads"

    # ------------------------------------------------------- Retrieval B
    AZURE_SEARCH_ENDPOINT: Optional[str] = None
    AZURE_SEARCH_API_KEY: Optional[str] = None
    AZURE_SEARCH_INDEX_NAME: str = "resumes-index"
    AZURE_SEARCH_SEMANTIC_CONFIG: str = "resumes-semantic-config"

    AZURE_STORAGE_CONNECTION_STRING: Optional[str] = None
    AZURE_STORAGE_CONTAINER_NAME: str = "resumes"

    # ------------------------------------------------------ Long memory
    COSMOS_ENDPOINT: Optional[str] = None
    COSMOS_KEY: Optional[str] = None
    COSMOS_DATABASE_NAME: str = "resume_search_db"
    COSMOS_CONTAINER_NAME: str = "chat_history"

    # --------------------------------------------------------- Retrieval
    DEFAULT_TOP_K: int = 8
    CHUNK_SIZE: int = 1500
    CHUNK_OVERLAP: int = 200
    SCORE_THRESHOLD: int = 25 

    @field_validator("ALLOWED_EXTENSIONS", mode="before")
    @classmethod
    def _normalize_extensions(cls, v):
        if isinstance(v, str):
            v = [x.strip() for x in v.split(",")]
        return [e.lower() if e.startswith(".") else f".{e.lower()}" for e in v]


@lru_cache
def get_settings() -> Settings:
    """Restituisce l'istanza (singleton, cached) delle impostazioni."""
    return Settings()
