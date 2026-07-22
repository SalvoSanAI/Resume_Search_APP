"""Backend di retrieval A: ChromaDB locale (persistenza su cartella locale).

Ogni file indicizzato produce:
  - N documenti "chunk" con id deterministico f"{file_key}__chunk_{i}"
  - 1 documento "manifest" con id deterministico f"{file_key}__manifest",
    contenente file_hash e chunk_count nei metadati.

Gli id deterministici (anziché uuid casuali) sono la chiave che permette la
re-indicizzazione conservativa: sappiamo sempre esattamente quali id
cancellare per un dato file, senza dover interrogare l'intero indice.
"""
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain_chroma import Chroma
from chromadb.config import Settings as ChromaSettings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings
from app.core.exceptions import RetrievalBackendError
from app.core.logging_config import get_logger
from app.services.llm_factory import get_embeddings_model
from app.services.retrieval.base import RetrievalBackend

logger = get_logger(__name__)

_CHUNK_INFIX = "__chunk_"
_MANIFEST_SUFFIX = "__manifest"


class ChromaRetrievalBackend(RetrievalBackend):
    def __init__(self) -> None:
        self.settings  = get_settings()
        persist_dir = Path(self.settings.CHROMA_PERSIST_DIR)
        persist_dir.mkdir(parents=True, exist_ok=True)

        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.settings.CHUNK_SIZE,
            chunk_overlap=self.settings.CHUNK_OVERLAP,
        )

        try:
            self._store = Chroma(
                collection_name=self.settings.CHROMA_COLLECTION_NAME,
                embedding_function=get_embeddings_model(),
                persist_directory=str(persist_dir),
                # Disattiva la telemetria anonima di ChromaDB (invio eventi a
                # PostHog): evita i log "Failed to send telemetry event..."
                client_settings=ChromaSettings(anonymized_telemetry=False),
            )
        except Exception as exc:  # noqa: BLE001
            raise RetrievalBackendError(f"Impossibile inizializzare ChromaDB: {exc}") from exc

    @staticmethod
    def _chunk_id(file_key: str, index: int) -> str:
        return f"{file_key}{_CHUNK_INFIX}{index}"

    @staticmethod
    def _manifest_id(file_key: str) -> str:
        return f"{file_key}{_MANIFEST_SUFFIX}"

    def get_manifest(self, file_key: str) -> Optional[Dict[str, Any]]:
        try:
            # Accesso diretto alla collection nativa chromadb per un get-by-id
            # puntuale: più esplicito e affidabile del wrapper langchain_chroma
            # per questo caso d'uso specifico.
            result = self._store._collection.get(ids=[self._manifest_id(file_key)])
        except Exception as exc:  # noqa: BLE001
            raise RetrievalBackendError(f"Errore lettura manifest su ChromaDB: {exc}") from exc

        metadatas = result.get("metadatas") or []
        if not metadatas:
            return None

        meta = metadatas[0]
        return {
            "file_hash": meta.get("file_hash"),
            "chunk_count": int(meta.get("chunk_count", 0)),
            "filepath": meta.get("filepath"),
            "candidate_name": meta.get("candidate_name"),
            "email": meta.get("email"),
            "phone": meta.get("phone"),
        }

    def delete_document(self, file_key: str, chunk_count: int) -> None:
        ids_to_delete = [self._manifest_id(file_key)] + [
            self._chunk_id(file_key, i) for i in range(chunk_count)
        ]
        try:
            self._store._collection.delete(ids=ids_to_delete)
            logger.info(
                "Rimossi %d documenti (manifest + %d chunk) per file_key=%s",
                len(ids_to_delete), chunk_count, file_key,
            )
        except Exception as exc:  # noqa: BLE001
            raise RetrievalBackendError(f"Errore cancellazione documenti su ChromaDB: {exc}") from exc

    def index_document(self, file_key: str, file_hash: str, text: str, metadata: Dict[str, Any]) -> int:
        try:
            chunks = self._splitter.split_text(text) or [text]
            chunk_ids = [self._chunk_id(file_key, i) for i in range(len(chunks))]
            chunk_metadata = {**metadata, "file_hash": file_hash, "doc_type": "chunk"}
            documents = [Document(page_content=chunk, metadata=chunk_metadata) for chunk in chunks]
            self._store.add_documents(documents, ids=chunk_ids)

            manifest_metadata = {
                **metadata,
                "file_hash": file_hash,
                "chunk_count": len(chunks),
                "doc_type": "manifest",
            }
            manifest_doc = Document(
                page_content=f"[manifest] {metadata.get('filename', '')}",
                metadata=manifest_metadata,
            )
            self._store.add_documents([manifest_doc], ids=[self._manifest_id(file_key)])

            logger.info(
                "Indicizzati %d chunk (+manifest) per '%s' su ChromaDB",
                len(chunks), metadata.get("filename"),
            )
            return len(chunks)
        except Exception as exc:  # noqa: BLE001
            raise RetrievalBackendError(f"Errore indicizzazione ChromaDB: {exc}") from exc

    def search(self, query: str, top_k: int) -> List[Document]:
        try:
            # Esclude sempre i documenti manifest dai risultati di ricerca:
            # contengono solo un placeholder, non testo del CV.
            results = self._store.similarity_search_with_relevance_scores(
                query, k=top_k, filter={"doc_type": "chunk"}
            )
        except Exception as exc:  # noqa: BLE001
            raise RetrievalBackendError(f"Errore ricerca su ChromaDB: {exc}") from exc

        print(results)
        
        documents: List[Document] = []
        for doc, score in results:
            score_float = float(score * 100)  # Converti in percentuale
            if score_float > self.settings.SCORE_THRESHOLD:
                doc.metadata["relevance_score"] = score
                documents.append(doc)

        return documents
