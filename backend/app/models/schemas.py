"""Schemi Pydantic condivisi tra i vari layer dell'applicazione."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# --------------------------------------------------------------------- Upload
class UploadedFileResult(BaseModel):
    filename: str
    filepath: str
    status: str  # "indexed" | "reindexed" | "unchanged" | "error"
    detail: Optional[str] = None
    candidate_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class UploadResponse(BaseModel):
    total_files: int
    indexed: int
    reindexed: int
    unchanged: int
    failed: int
    results: List[UploadedFileResult]


# -------------------------------------------------------------------- Search
class SearchRequest(BaseModel):
    job_description: str = Field(
        ..., min_length=10, description="Descrizione testuale della posizione lavorativa da ricercare."
    )
    top_k: int = Field(default=8, ge=1, le=50)


class KeywordExtractionResult(BaseModel):
    position_title: str = Field(description="Titolo sintetico della posizione lavorativa individuata")
    keywords: List[str] = Field(description="Elenco delle parole chiave/competenze rilevanti")
    seniority: Optional[str] = Field(default=None, description="Livello di seniority se deducibile")


class CandidateResult(BaseModel):
    position_searched: str
    candidate_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    filename: str
    filepath: str
    relevance_score: Optional[float] = None
    matched_snippet: Optional[str] = None


class SearchResponse(BaseModel):
    position_searched: str
    keywords_used: List[str]
    total_matches: int
    candidates: List[CandidateResult]


# ---------------------------------------------------------------------- Chat
class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    candidates: Optional[List[CandidateResult]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# -------------------------------------------------------------------- Health
class HealthResponse(BaseModel):
    status: str
    app_name: str
    retrieval_mode: str
    memory_mode: str
