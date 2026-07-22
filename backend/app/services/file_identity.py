"""Calcolo dell'identità di un file caricato: chiave stabile + hash del contenuto.

Usati per applicare una politica di re-indicizzazione CONSERVATIVA: se un file
con lo stesso nome viene ricaricato, i chunk precedentemente indicizzati vengono
cancellati e ricreati SOLO se il contenuto è realmente cambiato (hash diverso).
Se il contenuto è identico, l'upload è idempotente: non viene salvata una nuova
copia né rifatta l'indicizzazione (nessuna chiamata embedding sprecata).
"""
import hashlib


def compute_file_key(filename: str) -> str:
    """Chiave stabile derivata dal nome file (normalizzato: trim + lowercase).

    Usata come prefisso deterministico per generare gli id dei chunk e del
    manifest nel retrieval backend, così da poterli ritrovare e cancellare in
    modo affidabile ad ogni successivo upload con lo stesso nome file.
    """
    normalized = filename.strip().lower()
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:24]


def compute_content_hash(content: bytes) -> str:
    """Hash SHA-256 del contenuto binario del file.

    Confrontato con l'hash salvato nel manifest per rilevare se un file
    ricaricato con lo stesso nome è realmente cambiato.
    """
    return hashlib.sha256(content).hexdigest()
