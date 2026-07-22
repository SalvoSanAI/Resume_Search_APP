"""Estrazione delle parole chiave di una posizione lavorativa via LLM.

Usa LangChain (prompt + structured output) per trasformare una descrizione
testuale libera della posizione in un oggetto strutturato
(KeywordExtractionResult) con titolo, keyword e seniority, da usare poi
per interrogare il retrieval backend.
"""
from langchain_core.prompts import ChatPromptTemplate

from app.core.logging_config import get_logger
from app.models.schemas import KeywordExtractionResult
from app.services.llm_factory import get_chat_model

logger = get_logger(__name__)

_SYSTEM_PROMPT = """Sei un esperto HR/Talent Acquisition. Il tuo compito è analizzare
la descrizione di una posizione lavorativa fornita dall'utente ed estrarre:

1. position_title: un titolo sintetico e standard della posizione (es. "Senior Backend Developer Python")
2. keywords: una lista di 5-15 parole chiave molto specifiche e ricercabili
   (competenze tecniche, tecnologie, certificazioni, lingue, ruoli, anni di
   esperienza se menzionati). Evita parole generiche non discriminanti.
3. seniority: il livello di seniority se deducibile (es. "Junior", "Mid", "Senior", "Lead"), altrimenti null.

Rispondi esclusivamente tramite lo schema strutturato richiesto."""

_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", _SYSTEM_PROMPT),
        ("human", "Descrizione della posizione:\n\n{job_description}"),
    ]
)


def extract_keywords(job_description: str) -> KeywordExtractionResult:
    """Estrae titolo posizione, keyword e seniority da una job description."""
    llm = get_chat_model(temperature=0.0)
   
    structured_llm = llm.with_structured_output(KeywordExtractionResult)
    chain = _prompt | structured_llm
   
    result: KeywordExtractionResult = chain.invoke({"job_description": job_description})
    logger.info(
        "Posizione individuata: '%s' | keyword: %s", result.position_title, result.keywords
    )
    return result
