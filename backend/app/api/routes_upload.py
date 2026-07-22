"""Endpoint di upload dei CV (solo PDF e DOCX)."""
from typing import List

from fastapi import APIRouter, File, UploadFile

from app.core.logging_config import get_logger
from app.models.schemas import UploadResponse
from app.services.upload_service import process_uploaded_file

router = APIRouter(prefix="/upload", tags=["upload"])
logger = get_logger(__name__)


@router.post("", response_model=UploadResponse, summary="Carica uno o più CV (PDF/DOCX)")
async def upload_resumes(files: List[UploadFile] = File(...)) -> UploadResponse:
    """Accetta esclusivamente file .pdf e .docx (validazione lato servizio).

    Ogni file viene salvato tramite lo storage backend attivo (locale o
    Azure Blob Storage) e indicizzato nel retrieval backend attivo
    (ChromaDB o Azure AI Search), in base alla configurazione RETRIEVAL_MODE.

    Politica di re-indicizzazione CONSERVATIVA: se un file con lo stesso
    nome era già stato caricato in precedenza, viene ricalcolato l'hash del
    contenuto e confrontato con quello indicizzato:
      - hash invariato -> nessuna azione (upload idempotente)
      - hash diverso   -> vengono cancellati tutti i chunk precedentemente
                          indicizzati per quel file e ricreati da zero
    """
    results = []
    for upload_file in files:
        content = await upload_file.read()
        filename = upload_file.filename or "unknown_file"
        result = process_uploaded_file(filename, content)
        results.append(result)

    indexed = sum(1 for r in results if r.status == "indexed")
    reindexed = sum(1 for r in results if r.status == "reindexed")
    unchanged = sum(1 for r in results if r.status == "unchanged")
    failed = sum(1 for r in results if r.status == "error")

    logger.info(
        "Upload completato: %d nuovi, %d reindicizzati, %d invariati, %d falliti",
        indexed, reindexed, unchanged, failed,
    )

    return UploadResponse(
        total_files=len(results),
        indexed=indexed,
        reindexed=reindexed,
        unchanged=unchanged,
        failed=failed,
        results=results,
    )
