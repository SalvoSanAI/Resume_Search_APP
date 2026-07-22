"""Servizio applicativo per l'upload e l'indicizzazione dei CV.

Orchestrazione end-to-end di un singolo file caricato:
  1. validazione estensione/dimensione
  2. calcolo file_key (identità stabile del nome file) e file_hash (contenuto)
  3. controllo manifest esistente per applicare la politica CONSERVATIVA:
       - hash invariato  -> nessuna azione (idempotente, nessun costo embedding)
       - hash cambiato   -> cancella tutti i chunk precedenti, poi reindicizza
       - nessun manifest -> primo upload, indicizzazione normale
  4. salvataggio fisico (storage backend attivo)
  5. estrazione testo (pdf/docx)
  6. estrazione metadati (nome, email, telefono)
  7. indicizzazione nel retrieval backend attivo
"""
from pathlib import Path

from app.config import get_settings
from app.core.exceptions import FileTooLargeError, UnsupportedFileTypeError
from app.core.logging_config import get_logger
from app.models.schemas import UploadedFileResult
from app.services import entity_extractor
from app.services.document_parser import extract_text
from app.services.file_identity import compute_content_hash, compute_file_key
from app.services.retrieval.factory import get_retrieval_backend
from app.storage.storage_factory import get_storage_backend

logger = get_logger(__name__)


def _validate_file(filename: str, content: bytes) -> None:
    settings = get_settings()
    extension = Path(filename).suffix.lower()

    if extension not in settings.ALLOWED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"Il file '{filename}' ha estensione non ammessa. Ammesse: {settings.ALLOWED_EXTENSIONS}"
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise FileTooLargeError(
            f"Il file '{filename}' supera la dimensione massima di {settings.MAX_UPLOAD_SIZE_MB} MB."
        )


def process_uploaded_file(filename: str, content: bytes) -> UploadedFileResult:
    """Processa un singolo file caricato: valida, verifica idempotenza, salva, indicizza.

    Non solleva eccezioni verso il chiamante: eventuali errori vengono
    catturati e restituiti come risultato con status="error", in modo che
    un batch di più file non venga interrotto da un singolo fallimento.

    Lo `status` del risultato può essere:
      - "indexed"    -> primo upload di questo file, indicizzato
      - "reindexed"  -> stesso nome file, contenuto cambiato: rimossi i vecchi
                        chunk e reindicizzato da zero
      - "unchanged"  -> stesso nome file, contenuto identico: nessuna azione
      - "error"      -> validazione o elaborazione fallita
    """
    try:
        _validate_file(filename, content)

        file_key = compute_file_key(filename)
        file_hash = compute_content_hash(content)

        retrieval_backend = get_retrieval_backend()
        existing_manifest = retrieval_backend.get_manifest(file_key)

        if existing_manifest and existing_manifest.get("file_hash") == file_hash:
            logger.info(
                "File '%s' invariato rispetto alla versione già indicizzata (hash identico): "
                "reindicizzazione saltata.", filename,
            )
            return UploadedFileResult(
                filename=filename,
                filepath=existing_manifest.get("filepath") or "",
                status="unchanged",
                detail="Contenuto identico a una versione già indicizzata: nessuna azione eseguita.",
                candidate_name=existing_manifest.get("candidate_name") or None,
                email=existing_manifest.get("email") or None,
                phone=existing_manifest.get("phone") or None,
            )

        storage = get_storage_backend()
        filepath = storage.save(filename, content)
        text = _extract_text_from_bytes(filename, content)

        candidate_name = entity_extractor.guess_candidate_name(text, filename)
        email = entity_extractor.extract_email(text)
        phone = entity_extractor.extract_phone(text)

        metadata = {
            "filename": filename,
            "filepath": filepath,
            "candidate_name": candidate_name or "",
            "email": email or "",
            "phone": phone or "",
        }

        if existing_manifest:
            retrieval_backend.delete_document(file_key, existing_manifest["chunk_count"])
            logger.info(
                "File '%s' modificato rispetto alla versione precedente (hash diverso): "
                "rimossi %d chunk precedenti, reindicizzazione in corso.",
                filename, existing_manifest["chunk_count"],
            )

        retrieval_backend.index_document(file_key, file_hash, text, metadata)

        status = "reindexed" if existing_manifest else "indexed"

        return UploadedFileResult(
            filename=filename,
            filepath=filepath,
            status=status,
            candidate_name=candidate_name,
            email=email,
            phone=phone,
        )

    except Exception as exc:  # noqa: BLE001
        logger.error("Errore processando il file '%s': %s", filename, exc)
        return UploadedFileResult(
            filename=filename,
            filepath="",
            status="error",
            detail=str(exc),
        )


def _extract_text_from_bytes(filename: str, content: bytes) -> str:
    """Scrive i byte in un file temporaneo per riusare il parser basato su path.

    Il file viene creato con delete=False e chiuso esplicitamente prima di
    essere riletto da extract_text(). Con delete=True (comportamento di
    default), su Windows il file resta bloccato con handle esclusivo finché
    non viene chiuso: qualunque libreria che prova a riaprirlo per path
    (pypdf, python-docx) riceve un PermissionError (WinError 32 / Errno 13).
    Su Linux/macOS questo problema non si presenta, da cui l'incoerenza tra
    sistemi operativi. Il file temporaneo viene cancellato manualmente in un
    blocco finally, così il comportamento è corretto ovunque.
    """
    import os
    import tempfile

    suffix = Path(filename).suffix.lower()
    tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    tmp_path = tmp.name
    try:
        tmp.write(content)
        tmp.close()
        return extract_text(tmp_path)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
