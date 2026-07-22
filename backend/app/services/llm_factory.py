"""Factory per i modelli linguistici (chat) e di embedding.

Provider unico: **Azure OpenAI**, tramite le classi `AzureChatOpenAI` e
`AzureOpenAIEmbeddings` del pacchetto `langchain_openai` (sono le classi
ufficiali per Azure OpenAI in LangChain; non esiste un pacchetto separato
"langchain-azure-openai").

Supporta due modalità di autenticazione, selezionate da
`AZURE_OPENAI_USE_ENTRA_ID`:
  - API key (AZURE_OPENAI_API_KEY) — modalità più semplice.
  - Microsoft Entra ID (raccomandata in ambito enterprise) — nessuna chiave
    da gestire/ruotare, tramite DefaultAzureCredential + token provider.
"""
from functools import lru_cache

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel

from app.config import get_settings
from app.core.exceptions import ConfigurationError


def _get_entra_id_token_provider():
    """Crea un token provider per l'autenticazione Azure via Microsoft Entra ID."""
    try:
        from azure.identity import DefaultAzureCredential, get_bearer_token_provider
    except ImportError as exc:  # pragma: no cover
        raise ConfigurationError(
            "AZURE_OPENAI_USE_ENTRA_ID=true richiede il pacchetto 'azure-identity' "
            "(già incluso in requirements.txt)."
        ) from exc

    return get_bearer_token_provider(
        DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"
    )


def _validate_common_settings(settings) -> None:
    if not settings.AZURE_OPENAI_ENDPOINT:
        raise ConfigurationError("AZURE_OPENAI_ENDPOINT non configurato.")
    if not settings.AZURE_OPENAI_USE_ENTRA_ID and not settings.AZURE_OPENAI_API_KEY:
        raise ConfigurationError(
            "Configurare AZURE_OPENAI_API_KEY oppure impostare "
            "AZURE_OPENAI_USE_ENTRA_ID=true per l'autenticazione Entra ID."
        )


@lru_cache
def get_chat_model(temperature: float = 0.0) -> BaseChatModel:
    settings = get_settings()
    _validate_common_settings(settings)

    if not settings.AZURE_OPENAI_CHAT_DEPLOYMENT:
        raise ConfigurationError("AZURE_OPENAI_CHAT_DEPLOYMENT non configurato.")

    from langchain_openai import AzureChatOpenAI

    kwargs = dict(
        azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
        api_version=settings.AZURE_OPENAI_API_VERSION,
        azure_deployment=settings.AZURE_OPENAI_CHAT_DEPLOYMENT, #rappresenta il modello di chat da usare (es. gpt-4, gpt-35-turbo)
        temperature=temperature,
    )

    if settings.AZURE_OPENAI_USE_ENTRA_ID:
        kwargs["azure_ad_token_provider"] = _get_entra_id_token_provider()
    else:
        kwargs["api_key"] = settings.AZURE_OPENAI_API_KEY

    return AzureChatOpenAI(**kwargs)


@lru_cache
def get_embeddings_model() -> Embeddings:
    settings = get_settings()
    _validate_common_settings(settings)

    if not settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT:
        raise ConfigurationError("AZURE_OPENAI_EMBEDDING_DEPLOYMENT non configurato.")

    from langchain_openai import AzureOpenAIEmbeddings

    kwargs = dict(
        azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
        api_version=settings.AZURE_OPENAI_API_VERSION,
        azure_deployment=settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT, #rappresenta il modello di embedding da usare (es. text-embedding-ada-002)
    )

    if settings.AZURE_OPENAI_USE_ENTRA_ID:
        kwargs["azure_ad_token_provider"] = _get_entra_id_token_provider()
    else:
        kwargs["api_key"] = settings.AZURE_OPENAI_API_KEY

    return AzureOpenAIEmbeddings(**kwargs)
