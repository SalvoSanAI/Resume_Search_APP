"""Eccezioni di dominio ed exception handler centralizzati.

Avere eccezioni tipizzate (invece di sollevare HTTPException ovunque nel
codice di business) permette di:
  - testare la logica di servizio senza dipendere da FastAPI
  - avere risposte di errore uniformi verso il client
  - loggare in modo consistente
"""


from app.core.logging_config import get_logger

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging_config import get_logger

logger = get_logger(__name__)


class AppError(Exception):
    """Eccezione base per tutti gli errori applicativi noti."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code: str = "internal_error"

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class UnsupportedFileTypeError(AppError):
    status_code = status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
    error_code = "unsupported_file_type"


class FileTooLargeError(AppError):
    status_code = status.HTTP_413_CONTENT_TOO_LARGE
    error_code = "file_too_large"


class DocumentParsingError(AppError):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    error_code = "document_parsing_error"


class RetrievalBackendError(AppError):
    status_code = status.HTTP_502_BAD_GATEWAY
    error_code = "retrieval_backend_error"


class MemoryBackendError(AppError):
    status_code = status.HTTP_502_BAD_GATEWAY
    error_code = "memory_backend_error"


class ConfigurationError(AppError):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code = "configuration_error"


def _format_validation_errors(exc: RequestValidationError) -> str:
    """Trasforma gli errori strutturati di Pydantic in un messaggio leggibile.

    Esempio di riga prodotta: "job_description: field required a un minimo
    di 10 caratteri (valore: 'ciao')".
    """
    parts = []
    for err in exc.errors():
        # err["loc"] è tipo ("body", "job_description"): scartiamo "body"/"query"/ecc.
        field = ".".join(str(p) for p in err["loc"] if p not in ("body", "query", "path"))
        message = err.get("msg", "valore non valido")
        parts.append(f"{field}: {message}" if field else message)
    return "; ".join(parts) or "Richiesta non valida."

def register_exception_handlers(app: FastAPI) -> None:
    """Registra gli handler globali sull'istanza FastAPI."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        logger.warning("AppError [%s]: %s", exc.error_code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={"error_code": exc.error_code, "message": exc.message},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Errore non gestito: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error_code": "internal_error",
                "message": "Si è verificato un errore interno inatteso.",
            },
        )
    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Normalizza i 422 generati da FastAPI/Pydantic (schema non
        # rispettato: campo mancante, stringa troppo corta, numero fuori
        # range, ecc.) nello stesso formato {error_code, message} degli
        # altri errori, così il frontend ha un unico formato da leggere.
        message = _format_validation_errors(exc)
        logger.warning("Errore di validazione richiesta su %s: %s", request.url.path, message)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"error_code": "validation_error", "message": message},
        )
