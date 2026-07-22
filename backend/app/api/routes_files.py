"""Endpoint per aprire/scaricare un CV precedentemente indicizzato.

Necessario solo per RETRIEVAL_MODE=local: in quel caso il `filepath`
restituito da /upload e /search è un percorso assoluto sul filesystem del
server, che il browser NON può aprire direttamente (i browser bloccano la
navigazione verso URI file:// quando la pagina proviene da http/https, per
motivi di sicurezza). Servendo il file tramite questo endpoint HTTP, il
link funziona da qualunque postazione raggiunga il backend, non solo dalla
macchina dove risiede il file.

In RETRIEVAL_MODE=azure questo endpoint non serve: il `filepath` è già un
URL Azure Blob Storage (http/https) apribile direttamente.
"""
from pathlib import Path

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from app.config import RetrievalMode, get_settings
from app.core.exceptions import AppError
from app.core.logging_config import get_logger

router = APIRouter(prefix="/files", tags=["files"])
logger = get_logger(__name__)


class FileAccessError(AppError):
    status_code = 404
    error_code = "file_not_found"


@router.get("/download", summary="Apre/scarica un CV salvato localmente (solo RETRIEVAL_MODE=local)")
async def download_file(
    path: str = Query(..., description="Percorso assoluto del file, come restituito da filepath in /upload o /search")
) -> FileResponse:
    settings = get_settings()

    if settings.RETRIEVAL_MODE != RetrievalMode.LOCAL:
        raise FileAccessError(
            "Il download tramite questo endpoint è disponibile solo con RETRIEVAL_MODE=local. "
            "In modalità azure il filepath restituito è già un URL Azure Blob apribile direttamente."
        )

    base_dir = Path(settings.LOCAL_UPLOAD_DIR).resolve()
    requested = Path(path).resolve() #recuperare il percorso assoluto del file richiesto

    # Protezione path traversal: il file richiesto deve trovarsi dentro la
    # cartella di upload configurata, non in un punto arbitrario del filesystem.
    try:
        requested.relative_to(base_dir) #verifica se il percorso richiesto è relativo alla cartella base di upload
    except ValueError:
        logger.warning("Tentativo di accesso a un percorso fuori da LOCAL_UPLOAD_DIR: %s", path)
        raise FileAccessError("Percorso non consentito.")

    if not requested.is_file():
        raise FileAccessError("File non trovato: potrebbe essere stato rimosso dal filesystem.")

    return FileResponse(
        path=str(requested),
        filename=requested.name,
        content_disposition_type="inline",
    )
