"""Estrazione del testo grezzo da file PDF e DOCX.

Il modulo espone un'unica funzione pubblica `extract_text(path)` che
dispatcha in base all'estensione del file. Isolare questa logica qui
permette di sostituire facilmente il motore di estrazione (es. passare a
un servizio OCR) senza toccare il resto dell'applicazione.

L'estrazione è delegata ai DocumentLoader standard di LangChain
(`PyPDFLoader` e `Docx2txtLoader`), così da avere un'unica interfaccia
uniforme (`.load()` -> lista di `Document`) indipendentemente dal formato,
invece di gestire manualmente librerie diverse per ogni tipo di file.
"""
from pathlib import Path

from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader

from app.core.exceptions import DocumentParsingError, UnsupportedFileTypeError
from app.core.logging_config import get_logger
logger = get_logger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


def _extract_pdf_text(path: Path) -> str:
    try:
        loader = PyPDFLoader(str(path))
        documents = loader.load()
        pages_text = [doc.page_content or "" for doc in documents]
        return "\n".join(pages_text).strip()
    except Exception as exc:  # noqa: BLE001
        raise DocumentParsingError(f"Impossibile leggere il PDF '{path.name}': {exc}") from exc


def _extract_docx_text(path: Path) -> str:
    try:
        loader = Docx2txtLoader(str(path))
        documents = loader.load()
        # Docx2txtLoader restituisce un unico Document con l'intero contenuto
        # (paragrafi e testo delle tabelle inclusi, in ordine di apparizione nel file).
        text_parts = [doc.page_content for doc in documents if doc.page_content and doc.page_content.strip()]
        return "\n".join(part.strip() for part in text_parts).strip()
    except Exception as exc:  # noqa: BLE001
        raise DocumentParsingError(f"Impossibile leggere il DOCX '{path.name}': {exc}") from exc


def extract_text(path: Path | str) -> str:
    """Estrae il testo grezzo da un file PDF o DOCX.

    Solleva:
        UnsupportedFileTypeError: se l'estensione non è supportata.
        DocumentParsingError: se il parsing fallisce.
    """
    path = Path(path)
    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"Estensione '{extension}' non supportata. Ammesse: {sorted(SUPPORTED_EXTENSIONS)}"
        )

    if extension == ".pdf":
        text = _extract_pdf_text(path)
    else:
        text = _extract_docx_text(path)

    if not text:
        raise DocumentParsingError(
            f"Nessun testo estraibile da '{path.name}'. Il file potrebbe essere scansionato come immagine."
        )

    logger.info("Estratti %d caratteri da %s", len(text), path.name)
    return text