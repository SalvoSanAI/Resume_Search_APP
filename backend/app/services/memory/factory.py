"""Factory per il backend di memoria conversazionale (Strategy Pattern).

Punto unico da cui l'applicazione ottiene il memory backend attivo,
determinato dalla chiave di configurazione MEMORY_MODE.
"""
from functools import lru_cache

from app.config import MemoryMode, get_settings
from app.services.memory.base import MemoryBackend
from app.services.memory.cosmos_memory import CosmosMemoryBackend
from app.services.memory.ram_memory import RamMemoryBackend


@lru_cache
def get_memory_backend() -> MemoryBackend:
    settings = get_settings()
    if settings.MEMORY_MODE == MemoryMode.COSMOS:
        return CosmosMemoryBackend()
    return RamMemoryBackend()
