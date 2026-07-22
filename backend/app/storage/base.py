"""Interfaccia astratta per il deposito fisico dei file caricati (CV)."""
from abc import ABC, abstractmethod


class StorageBackend(ABC):
    @abstractmethod
    def save(self, filename: str, content: bytes) -> str:
        """Salva il file e restituisce il percorso/URI dove è stato depositato."""
        raise NotImplementedError

    @abstractmethod
    def read(self, path_or_uri: str) -> bytes:
        """Legge nuovamente i byte del file dal percorso/URI restituito da save()."""
        raise NotImplementedError
