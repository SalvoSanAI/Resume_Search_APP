"""Endpoint chatbot con memoria (short memory RAM oppure long memory Cosmos DB)."""
from fastapi import APIRouter

from app.models.schemas import ChatRequest, ChatResponse
from app.services.chat_service import handle_chat_message

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse, summary="Interagisci con l'assistente di recruiting")
async def chat(request: ChatRequest) -> ChatResponse:
    """Conversazione con memoria per sessione (`session_id`).

    Il backend di memoria (RAM o Cosmos DB) è determinato dalla chiave di
    configurazione MEMORY_MODE. Se il messaggio descrive una posizione
    lavorativa, l'assistente esegue anche la ricerca dei CV pertinenti.
    """
    return handle_chat_message(session_id=request.session_id, message=request.message)
