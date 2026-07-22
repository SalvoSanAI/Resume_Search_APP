"""Servizio chatbot conversazionale con memoria.

Il chatbot usa LangChain (`RunnableWithMessageHistory`) collegato al
memory backend attivo (RAM o Cosmos DB, tramite factory). Se il messaggio
dell'utente descrive una posizione lavorativa, il bot esegue anche la
ricerca dei CV pertinenti e la include nella risposta.
"""
from typing import Optional

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables.history import RunnableWithMessageHistory

from app.core.logging_config import get_logger
from app.models.schemas import ChatResponse, SearchResponse
from app.services.llm_factory import get_chat_model
from app.services.memory.factory import get_memory_backend
from app.services.resume_search_service import search_resumes

logger = get_logger(__name__)

_SYSTEM_PROMPT = """Sei un assistente di recruiting che aiuta un recruiter a trovare i
candidati più adatti a una posizione lavorativa, a partire dai CV già
caricati nel sistema. Rispondi in modo professionale e sintetico.

Quando ti vengono forniti dei risultati di ricerca CV, NON limitarti a
ripetere nome, email, telefono o nome file dei candidati: queste
informazioni sono già mostrate all'utente in una scheda dedicata subito
sotto la tua risposta, quindi ripeterle sarebbe ridondante. Il tuo compito
è invece dare un giudizio che la scheda da sola non può dare: quanti
candidati sono stati trovati, quale sembra il più adatto e perché, punti
di forza o lacune rispetto alla posizione richiesta, oppure suggerimenti
su come affinare la ricerca. Sii conciso (3-5 frasi). Puoi citare il nome
di un candidato quando è utile al discorso, ma senza rielencare i suoi
contatti o il file sorgente."""

_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", _SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="history"),
        ("human", "{input}"),
    ]
)


def _looks_like_job_description(message: str) -> bool:
    """Euristica leggera per capire se il messaggio descrive una posizione
    lavorativa (e quindi merita di attivare la ricerca CV)."""
    triggers = [
        "cerco", "cerca", "candidat", "posizione", "ricerca di personale",
        "profilo", "developer", "sviluppatore", "manager", "ingegnere",
        "analista", "esperienza", "competenze", "assumere", "hiring",
    ]
    lowered = message.lower()
    return any(t in lowered for t in triggers)


def handle_chat_message(session_id: str, message: str) -> ChatResponse:
    memory_backend = get_memory_backend()
    history = memory_backend.get_history(session_id)

    search_result: Optional[SearchResponse] = None
    if _looks_like_job_description(message):
        try:
            search_result = search_resumes(message, top_k=8)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Ricerca CV non riuscita durante la chat: %s", exc)

    llm = get_chat_model(temperature=0.3)
    chain = _prompt | llm | StrOutputParser()

    chain_with_history = RunnableWithMessageHistory(
        chain,
        lambda _session_id: history,
        input_messages_key="input",
        history_messages_key="history",
    )

    # Se abbiamo trovato dei candidati, arricchiamo l'input del modello con
    # nome, punteggio di rilevanza e frammento di testo pertinente per
    # ciascuno: informazioni utili per un giudizio qualitativo. Email,
    # telefono e nome file NON vengono passati all'LLM di proposito, dato
    # che sono già mostrati all'utente nella scheda candidato e non c'è
    # motivo che l'LLM li commenti o li ripeta nella risposta testuale.
    enriched_input = message
    if search_result and search_result.candidates:
        candidates_context = "\n".join(
            f"- {c.candidate_name or 'candidato senza nome rilevato'} "
            f"(rilevanza: {round((c.relevance_score or 0) * 100)}%): "
            f"{c.matched_snippet or 'nessun estratto disponibile'}"
            for c in search_result.candidates
        )
        enriched_input = (
            f"{message}\n\n"
            f"Risultati della ricerca CV per la posizione "
            f"'{search_result.position_searched}' (contatti e file sono già "
            f"visibili all'utente in una scheda separata, non ripeterli):\n"
            f"{candidates_context}"
        )

    response: str = chain_with_history.invoke(
        {"input": enriched_input},
        config={"configurable": {"session_id": session_id}},
    )

    return ChatResponse(
        session_id=session_id,
        reply=response,
        candidates=search_result.candidates if search_result else None,
    )
