// src/api.js
//
// Centralizza le chiamate REST verso il backend "Resume Search by Keywords"
// (vedi app/api/routes_*.py nel progetto backend). Usa fetch nativo, in
// linea con l'approccio del template di riferimento (nessuna libreria HTTP
// aggiuntiva).
//
// In sviluppo, Vite non offre un campo "proxy" analogo a CRA: le chiamate
// vanno quindi dirette verso l'URL assoluto del backend (CORS_ORIGINS nel
// backend è già aperto di default). Configurabile via VITE_API_BASE_URL.

export const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

async function parseErrorMessage(response) {
  try {
    const data = await response.json();

    // Formato normalizzato dal backend: {error_code, message} (vedi
    // register_exception_handlers in app/core/exceptions.py) — copre sia i
    // nostri AppError sia i 422 di validazione Pydantic.
    if (data.message) return data.message;

    // Fallback difensivo per il formato grezzo di FastAPI/Starlette
    // ({"detail": [...]} o {"detail": "..."}), nel caso una richiesta non
    // passasse dal nostro exception handler globale.
    if (Array.isArray(data.detail)) {
      return data.detail.map((d) => d.msg || JSON.stringify(d)).join('; ');
    }
    if (typeof data.detail === 'string') return data.detail;

    return `Errore HTTP ${response.status}`;
  } catch {
    return `Errore HTTP ${response.status}`;
  }
}

/**
 * Carica uno o più CV (.pdf/.docx) tramite POST /upload.
 * @param {FileList|File[]} files
 * @returns {Promise<object>} UploadResponse
 */
export async function uploadResumes(files) {
  const formData = new FormData();
  Array.from(files).forEach((file) => formData.append('files', file));

  const response = await fetch(`${API_BASE}/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return response.json();
}

/**
 * Cerca i CV pertinenti a una posizione lavorativa tramite POST /search.
 * @param {string} jobDescription
 * @param {number} topK
 * @returns {Promise<object>} SearchResponse
 */
export async function searchResumes(jobDescription, topK = 8) {
  const response = await fetch(`${API_BASE}/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ job_description: jobDescription, top_k: topK }),
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return response.json();
}

/**
 * Invia un messaggio all'assistente conversazionale tramite POST /chat.
 * @param {string} sessionId
 * @param {string} message
 * @returns {Promise<object>} ChatResponse
 */
export async function sendChatMessage(sessionId, message) {
  const response = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message }),
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return response.json();
}

/**
 * Verifica lo stato del servizio tramite GET /health.
 * @returns {Promise<object>} HealthResponse
 */
export async function checkHealth() {
  const response = await fetch(`${API_BASE}/health`);
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return response.json();
}
