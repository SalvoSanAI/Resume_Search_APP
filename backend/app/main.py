"""Entrypoint dell'applicazione FastAPI.

Avvio:
    uvicorn app.main:app --reload

La modalità di retrieval (ChromaDB locale / Azure AI Search) e la modalità
di memoria (RAM / Cosmos DB) sono determinate esclusivamente dalle
variabili d'ambiente RETRIEVAL_MODE e MEMORY_MODE (vedi app/config.py e
.env.example).
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_chat, routes_files, routes_health, routes_search, routes_upload
from app.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)
settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "API enterprise per la ricerca di CV (PDF/DOCX) rilevanti rispetto "
        "a una descrizione di posizione lavorativa, tramite estrazione "
        "automatica di parole chiave (LLM) e retrieval semantico/ibrido "
        "(LangChain + ChromaDB o Azure AI Search)."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(routes_health.router, prefix=settings.API_V1_PREFIX)
app.include_router(routes_upload.router, prefix=settings.API_V1_PREFIX)
app.include_router(routes_search.router, prefix=settings.API_V1_PREFIX)
app.include_router(routes_chat.router, prefix=settings.API_V1_PREFIX)
app.include_router(routes_files.router, prefix=settings.API_V1_PREFIX)


@app.on_event("startup")
async def on_startup() -> None:
    logger.info(
        "Avvio '%s' | RETRIEVAL_MODE=%s | MEMORY_MODE=%s | LLM=Azure OpenAI (deployment=%s)",
        settings.APP_NAME,
        settings.RETRIEVAL_MODE.value,
        settings.MEMORY_MODE.value,
        settings.AZURE_OPENAI_CHAT_DEPLOYMENT,
    )
