"""Estrazione di metadati anagrafici (nome, email, telefono) da un CV.

Email e telefono sono estratti in modo affidabile via regex.
Il nome del candidato è per natura ambiguo da un testo libero: si usa
un'euristica leggera (prime righe del documento, filtrando righe che
sembrano intestazioni/sezioni) con fallback al nome del file. Il modulo è
isolato così, in futuro, l'euristica può essere sostituita da una chiamata
LLM dedicata senza impattare il resto del sistema.
"""
import re
from pathlib import Path
from typing import Optional

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

# Copre formati comuni: +39 333 1234567, (333) 123-4567, 333.123.4567, 3331234567
PHONE_REGEX = re.compile(
    r"(?:(?:\+|00)\d{1,3}[\s.-]?)?(?:\(\d{1,4}\)[\s.-]?)?\d{2,4}[\s.-]?\d{3,4}[\s.-]?\d{3,4}"
)

NON_NAME_KEYWORDS = {
    "curriculum", "vitae", "resume", "cv", "profilo", "profile", "contatti",
    "contact", "esperienza", "experience", "istruzione", "education",
    "competenze", "skills", "summary", "objective", "obiettivo",
}


def extract_email(text: str) -> Optional[str]:
    match = EMAIL_REGEX.search(text)
    return match.group(0) if match else None 


def extract_phone(text: str) -> Optional[str]:
    for candidate in PHONE_REGEX.finditer(text):
        digits = re.sub(r"\D", "", candidate.group(0))
        # Evita falsi positivi (es. anni, codici corti)
        if 8 <= len(digits) <= 15:
            return candidate.group(0).strip()
    return None


def guess_candidate_name(text: str, filename: str) -> Optional[str]:
    lines = [l.strip() for l in text.splitlines() if l.strip()]

    for line in lines[:8]:
        lowered = line.lower()
        if any(kw in lowered for kw in NON_NAME_KEYWORDS):
            continue
        if EMAIL_REGEX.search(line) or PHONE_REGEX.search(line):
            continue
        words = line.split()
        # Un nome plausibile: 2-4 parole, prevalentemente alfabetiche, no cifre
        if 2 <= len(words) <= 4 and all(w.replace("-", "").isalpha() for w in words):
            return line.title()

    # Fallback: deduci dal nome del file (es. "Mario_Rossi_CV.pdf")
    stem = Path(filename).stem
    stem = re.sub(r"(?i)(curriculum|resume|cv)", "", stem)
    stem = re.sub(r"[_\-.]+", " ", stem).strip()
    return stem.title() if stem else None
