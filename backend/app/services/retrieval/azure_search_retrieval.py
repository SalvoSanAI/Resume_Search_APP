"""Backend di retrieval B: Azure AI Search con ricerca ibrida
(keyword search + semantic search), come richiesto dalle specifiche.

Come per il backend ChromaDB, ogni file produce N documenti "chunk" + 1
documento "manifest" con id deterministici legati a `file_key`, per
supportare la re-indicizzazione conservativa (cancella e ricrea solo se il
contenuto è cambiato).

Nota tecnica sulle chiavi documento: `AzureSearch.add_texts` di
langchain_community codifica in base64 url-safe le chiavi fornite tramite
`keys=[...]` prima di scriverle come id del documento (i nomi dei campi
Azure AI Search ammettono solo un set ristretto di caratteri). Per poter
rileggere (`get_document`) o cancellare (`delete`) un documento per chiave
dobbiamo quindi applicare la stessa codifica quando costruiamo le chiavi
"logiche" (file_key/manifest/chunk) in id effettivi dell'indice.
"""
import base64
import json
from typing import Any, Dict, List, Optional

from azure.core.exceptions import ResourceNotFoundError
from langchain_community.vectorstores.azuresearch import AzureSearch
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings
from app.core.exceptions import ConfigurationError, RetrievalBackendError
from app.core.logging_config import get_logger
from app.services.llm_factory import get_embeddings_model
from app.services.retrieval.base import RetrievalBackend

logger = get_logger(__name__)

_CHUNK_INFIX = "__chunk_"
_MANIFEST_SUFFIX = "__manifest"


class AzureSearchRetrievalBackend(RetrievalBackend):
    def __init__(self) -> None:
        self.settings = get_settings()

        if not all([self.settings.AZURE_SEARCH_ENDPOINT, self.settings.AZURE_SEARCH_API_KEY]):
            raise ConfigurationError(
                "AZURE_SEARCH_ENDPOINT e AZURE_SEARCH_API_KEY sono richieste per RETRIEVAL_MODE=azure."
            )

        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.settings.CHUNK_SIZE,
            chunk_overlap=self.settings.CHUNK_OVERLAP,
        )

        try:
            # search_type="hybrid" combina keyword (BM25) + vector search;
            # semantic_configuration_name abilita il re-ranking semantico
            # nativo di Azure AI Search -> retrieval ibrido richiesto dalle specifiche.
            self._store = AzureSearch(
                azure_search_endpoint=self.settings.AZURE_SEARCH_ENDPOINT,
                azure_search_key=self.settings.AZURE_SEARCH_API_KEY,
                index_name=self.settings.AZURE_SEARCH_INDEX_NAME,
                embedding_function=get_embeddings_model().embed_query,
                search_type="semantic_hybrid",
                semantic_configuration_name=self.settings.AZURE_SEARCH_SEMANTIC_CONFIG, #parametro per la ricerca semantica
            )
        except Exception as exc:  # noqa: BLE001
            raise RetrievalBackendError(f"Impossibile inizializzare Azure AI Search: {exc}") from exc

    @staticmethod
    def _chunk_key(file_key: str, index: int) -> str:
        return f"{file_key}{_CHUNK_INFIX}{index}"

    @staticmethod
    def _manifest_key(file_key: str) -> str:
        return f"{file_key}{_MANIFEST_SUFFIX}"

    @staticmethod
    def _encode_key(raw_key: str) -> str:
        """Replica la codifica base64 url-safe applicata internamente da
        AzureSearch.add_texts alle chiavi passate via `keys=[...]`."""
        return base64.urlsafe_b64encode(raw_key.encode("utf-8")).decode("ascii")

    def get_manifest(self, file_key: str) -> Optional[Dict[str, Any]]:
        encoded_key = self._encode_key(self._manifest_key(file_key))
        try:
            doc= self._store.client.get_document(key=encoded_key)
        except ResourceNotFoundError:
            return None
        except Exception as exc:  # noqa: BLE001
            raise RetrievalBackendError(f"Errore lettura manifest su Azure AI Search: {exc}") from exc

        try:
            metadata = json.loads(doc.get("metadata", "{}"))
        except (TypeError, ValueError):
            metadata = {}

        return {
            "file_hash": metadata.get("file_hash"),
            "chunk_count": int(metadata.get("chunk_count", 0)),
            "filepath": metadata.get("filepath"),
            "candidate_name": metadata.get("candidate_name"),
            "email": metadata.get("email"),
            "phone": metadata.get("phone"),
        }

    def delete_document(self, file_key: str, chunk_count: int) -> None:
        raw_ids = [self._manifest_key(file_key)] + [
            self._chunk_key(file_key, i) for i in range(chunk_count)
        ]
        encoded_ids = [self._encode_key(r) for r in raw_ids]
        try:
            self._store.delete(ids=encoded_ids)
            logger.info(
                "Rimossi %d documenti (manifest + %d chunk) per file_key=%s",
                len(encoded_ids), chunk_count, file_key,
            )
        except Exception as exc:  # noqa: BLE001
            raise RetrievalBackendError(f"Errore cancellazione documenti su Azure AI Search: {exc}") from exc

    def index_document(self, file_key: str, file_hash: str, text: str, metadata: Dict[str, Any]) -> int:
        try:
            chunks = self._splitter.split_text(text) or [text]
            chunk_ids = [self._chunk_key(file_key, i) for i in range(len(chunks))]
            chunk_metadata = {**metadata, "file_hash": file_hash, "doc_type": "chunk"}
            documents = [Document(page_content=chunk, metadata=chunk_metadata) for chunk in chunks]
            self._store.add_documents(documents, keys=chunk_ids)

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
            self._store.add_documents([manifest_doc], keys=[self._manifest_key(file_key)])

            logger.info(
                "Indicizzati %d chunk (+manifest) per '%s' su Azure AI Search",
                len(chunks), metadata.get("filename"),
            )
            return len(chunks)
        except Exception as exc:  # noqa: BLE001
            raise RetrievalBackendError(f"Errore indicizzazione Azure AI Search: {exc}") from exc

    def search(self, query: str, top_k: int) -> List[Document]:
        try:
            results = self._store.similarity_search_with_score(query=query, k=top_k)
        except Exception as exc:  # noqa: BLE001
            raise RetrievalBackendError(f"Errore ricerca su Azure AI Search: {exc}") from exc

        # Esclude sempre i documenti manifest dai risultati di ricerca.
        #return [d for d in results if d.metadata.get("doc_type") != "manifest"]
        return [doc for doc, score in results 
                if doc.metadata.get("doc_type") != "manifest" 
                and float(score * 100) > self.settings.SCORE_THRESHOLD]
