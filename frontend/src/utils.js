// src/utils.js
import { API_BASE } from './api';

/**
 * Converte il filepath restituito dal backend in un href cliccabile.
 *
 * Due casi, coerenti con StorageBackend nel backend:
 *  - RETRIEVAL_MODE=azure -> filepath è già un URL Azure Blob (http/https),
 *    usato così com'è: apribile direttamente da qualunque postazione.
 *  - RETRIEVAL_MODE=local -> filepath è un percorso assoluto sul filesystem
 *    del BACKEND (es. "C:\Users\...\file.pdf" o "/home/.../file.pdf"), non
 *    del browser. Un link file:// funzionerebbe solo se il browser gira
 *    sulla stessa macchina del backend, e comunque i browser moderni
 *    bloccano silenziosamente la navigazione verso file:// quando la
 *    pagina è servita da http/https (il click non fa nulla). Passiamo
 *    quindi dall'endpoint GET /files/download del backend (vedi
 *    app/api/routes_files.py), che serve il file in streaming via HTTP:
 *    funziona da qualunque postazione raggiunga il backend.
 */
export function toFileHref(filepath) {
  if (!filepath) return null;
  if (/^https?:\/\//i.test(filepath)) return filepath;

  return `${API_BASE}/files/download?path=${encodeURIComponent(filepath)}`;
}
