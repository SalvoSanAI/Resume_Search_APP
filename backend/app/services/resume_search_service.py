"""Servizio applicativo di ricerca CV.

Orchestrazione:
  1. estrazione parole chiave dalla job description (LLM)
  2. retrieval dei CV rilevanti (backend attivo: ChromaDB o Azure AI Search)
  3. deduplica per file sorgente (un CV può generare più chunk rilevanti)
  4. composizione del riepilogo richiesto dalle specifiche
"""
from typing import Dict, List

from langchain_core import documents
from langchain_core.documents import Document

from app.core.logging_config import get_logger
from app.models.schemas import CandidateResult, SearchResponse
from app.services.keyword_extractor import extract_keywords
from app.services.retrieval.factory import get_retrieval_backend

logger = get_logger(__name__)


def _build_search_query(position_title: str, keywords: List[str], seniority_level: str = "") -> str:
    query_parts = f"Posizione: {position_title},  Competenze richieste: {', '.join(keywords)}"
    if seniority_level:
        query_parts += f" Livello di seniorità: {seniority_level}"
    return query_parts

def _documents_to_candidates(position_title: str, documents: List[Document]) -> List[CandidateResult]:
    """Deduplica i chunk per file sorgente, tenendo il punteggio migliore."""
    best_by_file: Dict[str, CandidateResult] = {}

    for doc in documents:
        meta = doc.metadata or {}
        filepath = meta.get("filepath", "sconosciuto")
        score = meta.get("relevance_score")

        candidate = CandidateResult(
            position_searched=position_title,
            candidate_name=meta.get("candidate_name") or None,
            email=meta.get("email") or None,
            phone=meta.get("phone") or None,
            filename=meta.get("filename", "sconosciuto"),
            filepath=filepath,
            relevance_score=score,
            matched_snippet=doc.page_content[:300],
        )

        existing = best_by_file.get(filepath)
        if existing is None or (score is not None and (existing.relevance_score or 0) < score):
            best_by_file[filepath] = candidate

    # Ordina per rilevanza decrescente quando disponibile
    return sorted(
        best_by_file.values(),
        key=lambda c: c.relevance_score if c.relevance_score is not None else 0,
        reverse=True,
    )


def search_resumes(job_description: str, top_k: int) -> SearchResponse:
    extraction = extract_keywords(job_description)
    query = _build_search_query(extraction.position_title, extraction.keywords, extraction.seniority or "")
    retrieval_backend = get_retrieval_backend()
    documents = retrieval_backend.search(query, top_k=top_k)

    candidates = _documents_to_candidates(extraction.position_title, documents)

    logger.info(
        "Ricerca completata per '%s': %d candidati trovati", extraction.position_title, len(candidates)
    )
    
    return SearchResponse(
        position_searched=extraction.position_title,
        keywords_used=extraction.keywords,
        total_matches=len(candidates),
        candidates=candidates,
    )
