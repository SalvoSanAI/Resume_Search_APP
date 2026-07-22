"""Interfaccia astratta per il backend di memoria della chat (Strategy Pattern).

Restituisce sempre un oggetto `BaseChatMessageHistory` di LangChain: questo
permette di plugarlo direttamente in `RunnableWithMessageHistory` senza che
il resto del codice sappia se la history vive in RAM o su Cosmos DB.
"""
from abc import ABC, abstractmethod

from langchain_core.chat_history import BaseChatMessageHistory


class MemoryBackend(ABC):
    @abstractmethod
    def get_history(self, session_id: str) -> BaseChatMessageHistory:
        raise NotImplementedError
