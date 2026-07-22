"""Interfaccia astratta per il retrieval dei CV (Strategy Pattern).

Qualunque backend concreto (ChromaDB locale, Azure AI Search, ecc.) deve
implementare questa interfaccia. Il resto dell'applicazione dipende solo
da `RetrievalBackend`, mai dalle classi concrete.

Il contratto include un meccanismo di "manifest" per file, necessario per
supportare la re-indicizzazione CONSERVATIVA: al ri-caricamento di un file
con lo stesso nome, i chunk vengono cancellati e ricreati solo se il
contenuto è cambiato (hash diverso). Vedi `app.services.upload_service`.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from langchain_core.documents import Document


class RetrievalBackend(ABC):
    @abstractmethod
    def get_manifest(self, file_key: str) -> Optional[Dict[str, Any]]:
        """Restituisce il manifest di un file già indicizzato in precedenza.

        Il dict contiene almeno {"file_hash": str, "chunk_count": int}, oltre
        agli altri metadati del file (filepath, candidate_name, email, phone),
        utili per rispondere senza dover rileggere/riparsare il file quando il
        contenuto risulta invariato. Restituisce None se il file_key non è mai
        stato indicizzato.
        """
        raise NotImplementedError

    @abstractmethod
    def delete_document(self, file_key: str, chunk_count: int) -> None:
        """Cancella il manifest e tutti i `chunk_count` chunk precedentemente
        indicizzati per questo file_key. Va chiamato prima di re-indicizzare
        un file il cui contenuto è cambiato rispetto alla versione precedente.
        """
        raise NotImplementedError

    @abstractmethod
    def index_document(self, file_key: str, file_hash: str, text: str, metadata: Dict[str, Any]) -> int:
        """Suddivide il testo in chunk (chunking), calcola gli embedding e
        indicizza i chunk con id deterministici legati a `file_key`. Scrive
        inoltre un documento manifest con `file_hash` e numero di chunk, per
        permettere controlli di idempotenza ai successivi upload. Restituisce
        il numero di chunk creati.
        """
        raise NotImplementedError

    @abstractmethod
    def search(self, query: str, top_k: int) -> List[Document]:
        """Esegue la ricerca (semantica o ibrida) e restituisce i Document
        rilevanti. I documenti manifest sono sempre esclusi dai risultati.
        """
        raise NotImplementedError
