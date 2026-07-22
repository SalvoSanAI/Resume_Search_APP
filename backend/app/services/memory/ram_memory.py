"""Backend di memoria A: short memory, mantenuta in RAM.

Ogni sessione ha una propria ChatMessageHistory in-process. Non
persistente: viene persa al riavvio del servizio (per progettazione: è la
modalità "veloce e leggera").
"""
from typing import Dict

from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.chat_history import BaseChatMessageHistory

from app.core.logging_config import get_logger
from app.services.memory.base import MemoryBackend

logger = get_logger(__name__)


class RamMemoryBackend(MemoryBackend):
    def __init__(self) -> None:
        self._sessions: Dict[str, ChatMessageHistory] = {}

    def get_history(self, session_id: str) -> BaseChatMessageHistory:
        if session_id not in self._sessions:
            logger.info("Creata nuova sessione di memoria RAM: %s", session_id)
            self._sessions[session_id] = ChatMessageHistory()
        return self._sessions[session_id]
