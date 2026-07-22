# Resume Search — Frontend (Vite)

Interfaccia React per il backend **Resume Search by Keywords** (FastAPI +
LangChain). Consente di caricare CV (PDF/DOCX), cercare i candidati più
pertinenti a partire dalla descrizione di una posizione lavorativa e
interagire con l'assistente di recruiting conversazionale.

Questo progetto nasce adattando un template Vite + React 19 + `lucide-react`
al backend descritto sopra. Rispetto al template originale:

- Le chiamate API puntavano a rotte di un altro backend generico
  (`/api/rag/upload/v1/...`, `/api/rag/chat/v1/...`); sono state sostituite
  con quelle reali del nostro FastAPI (`/api/v1/upload`, `/api/v1/search`,
  `/api/v1/chat`, `/api/v1/health`), centralizzate in `src/api.js`.
- Aggiunta la tab **Cerca** (assente nel template, ma centrale nel nostro
  progetto): descrizione posizione → estrazione parole chiave → elenco
  candidati con nome, email, telefono, file e punteggio di rilevanza.
- La tab **Upload** ora riflette lo stato reale restituito dal backend per
  ogni file: `indexed` (nuovo), `reindexed` (contenuto cambiato),
  `unchanged` (contenuto identico, nessuna azione), `error`.
- La tab **Chat** legge il campo `reply` (non `response`) della risposta e
  mostra gli eventuali candidati suggeriti dall'assistente. Il pulsante
  "Nuova Chat" resetta solo lato client (il backend non espone ancora un
  endpoint per cancellare la history di una sessione — vedi commento in
  `ChatTab.jsx`).
- Mantenuti: toolchain Vite, `eslint.config.js` flat config, icone
  `lucide-react`, stile a oggetti JS inline (nessun CSS-in-file), stessa
  palette colori e stessi pattern (card bianche, overlay di caricamento,
  bottoni a gradiente) del template di riferimento.

## Struttura del progetto

```
resume_search_frontend/
├── index.html                      # entrypoint HTML (Vite)
├── vite.config.js
├── eslint.config.js
├── src/
│   ├── main.jsx                    # entrypoint React
│   ├── index.css                   # reset minimale + keyframes spin
│   ├── api.js                      # tutte le chiamate REST al backend
│   ├── styles.js                   # oggetti di stile condivisi tra le tab
│   ├── utils.js                    # toFileHref: converte filepath in link apribile
│   ├── App.jsx                     # header + tab Upload/Cerca/Chat + badge stato
│   └── components/
│       ├── UploadTab.jsx           # upload CV (POST /upload)
│       ├── SearchTab.jsx           # ricerca per posizione (POST /search)
│       ├── ChatTab.jsx             # assistente conversazionale (POST /chat)
│       └── CandidateCard.jsx       # card candidato condivisa tra Cerca e Chat
├── public/
│   └── favicon.svg
├── package.json
└── .env.example
```

## Installazione

Requisiti: Node.js 20+

```bash
npm install
```

## Sviluppo locale

Il backend FastAPI deve essere in esecuzione su `http://localhost:8000`
(vedi il progetto backend, `uvicorn app.main:app --reload`). A differenza
di Create React App, Vite non ha un campo `"proxy"` in `package.json`: le
chiamate vengono fatte direttamente verso l'URL assoluto del backend
(`VITE_API_BASE_URL`, di default `http://localhost:8000/api/v1`), che deve
quindi avere CORS abilitato per l'origine del frontend — nel backend è già
aperto di default (`CORS_ORIGINS=["*"]` in `app/config.py`).

```bash
npm run dev
```

L'app sarà disponibile su `http://localhost:5173` (porta di default Vite).

Per puntare a un backend diverso, creare un `.env.local` (vedi
`.env.example`):

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

## Build di produzione

```bash
npm run build
```

Se il backend è ospitato altrove, valorizzare `VITE_API_BASE_URL` prima
del build (Vite legge le variabili `VITE_*` in fase di build, non a
runtime):

```bash
VITE_API_BASE_URL=https://<il-tuo-backend>/api/v1 npm run build
```

## Lint

```bash
npm run lint
```

## Funzionalità

- **Upload CV**: selezione multipla, limitata a `.pdf`/`.docx`. Overlay di
  caricamento durante l'elaborazione; a completamento, riepilogo conteggi
  (nuovi/aggiornati/invariati/falliti) e dettaglio per singolo file.
- **Cerca candidati**: descrizione della posizione in linguaggio naturale
  → parole chiave estratte via LLM (mostrate come chip) → elenco candidati
  ordinato per rilevanza, con contatti, **percorso del file cliccabile per
  aprirlo subito** e frammento di testo pertinente.
- **Chat**: conversazione con memoria di sessione (`session_id` generato
  client-side), utile per richieste discorsive o di follow-up; gli
  eventuali candidati suggeriti dall'assistente vengono mostrati con la
  **stessa card** (`src/components/CandidateCard.jsx`) usata dalla tab
  Cerca, link al file incluso — le due tab condividono lo stesso
  componente per garantire una formattazione identica.
- **Badge di stato backend**: interroga `GET /health` all'avvio e mostra
  se il backend è raggiungibile e in quale modalità retrieval/memoria sta
  operando.

### Nota sui link ai file (`src/utils.js`)

Il percorso del CV restituito dal backend viene convertito in un link
cliccabile da `toFileHref()`:
- se `RETRIEVAL_MODE=azure`, il `filepath` è già un URL Azure Blob
  (http/https) e funziona sempre, da qualunque postazione;
- se `RETRIEVAL_MODE=local`, il `filepath` è un percorso assoluto sul
  filesystem del **backend** (non del browser). Il link punta quindi
  all'endpoint `GET /api/v1/files/download?path=...` (vedi
  `app/api/routes_files.py` nel backend), che serve il file in streaming
  via HTTP. Un link diretto `file://` non è stato usato perché i browser
  bloccano silenziosamente la navigazione verso `file://` quando la pagina
  è servita da http/https (il click non produce alcun effetto visibile) e,
  anche quando permesso, funzionerebbe solo se il browser gira sulla
  stessa macchina del backend — passando dall'endpoint HTTP il link
  funziona invece da qualunque postazione raggiunga il backend.
