"""Endpoint di ricerca CV a partire dalla descrizione di una posizione lavorativa."""
from fastapi import APIRouter

from app.models.schemas import SearchRequest, SearchResponse
from app.services.resume_search_service import search_resumes

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse, summary="Cerca i CV più pertinenti a una posizione")
async def search(request: SearchRequest) -> SearchResponse:
    """Dato un prompt che descrive una posizione lavorativa:

    1. estrae le parole chiave della posizione tramite modello AI
    2. recupera i CV più pertinenti dal retrieval backend attivo
    3. restituisce, per ogni candidato: posizione, nome, email, telefono,
       nome file e percorso del CV trovato
    """
    return search_resumes(job_description=request.job_description, top_k=request.top_k)
