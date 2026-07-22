# Resume Search by Keywords

Applicazione **enterprise-ready** per la ricerca automatica di CV (PDF/DOCX)
pertinenti rispetto alla descrizione di una posizione lavorativa, tramite
estrazione di parole chiave via AI e retrieval semantico/ibrido.

## Indice

- [Architettura](#architettura)
- [Funzionalità](#funzionalità)
- [Chiavi di configurazione](#chiavi-di-configurazione)
- [Installazione](#installazione)
- [Avvio](#avvio)
- [Endpoint API](#endpoint-api)
- [Struttura del progetto](#struttura-del-progetto)
- [Note di design enterprise](#note-di-design-enterprise)

## Architettura

```
Client ──▶ FastAPI ──▶ LangChain (orchestrator)
                          │
              ┌───────────┴───────────┐
              ▼                       ▼
      Keyword Extraction        Retrieval (Strategy)
      (LLM strutturato)      ┌─────────┴─────────┐
                              ▼                   ▼
                        ChromaDB locale    Azure AI Search
                        (+ filesystem)     (+ Blob Storage)

                       Chat memory (Strategy)
                     ┌───────────┴───────────┐
                     ▼                       ▼
              RAM (in-process)         Azure Cosmos DB
```

Il progetto usa il pattern **Strategy** per rendere intercambiabili, tramite
semplici chiavi di configurazione, sia il layer di retrieval sia il layer
di memoria conversazionale, senza toccare la logica applicativa.

## Funzionalità

1. **Upload dedicato** (`/api/v1/upload`) che accetta esclusivamente file
   `.pdf` e `.docx`, con validazione di estensione e dimensione.
2. **FastAPI** come layer di collegamento REST verso il frontend/client.
3. **LangChain** come orchestrator per chain LLM, retrieval e memoria.
4. **Doppio retrieval**, guidato dalla chiave `RETRIEVAL_MODE`:
   - `local`: **ChromaDB** locale + file depositati in una cartella locale.
   - `azure`: **Azure AI Search** (retrieval ibrido keyword + semantic) +
     file depositati su un container Azure Storage.
5. **Chatbot con memoria**, guidato dalla chiave `MEMORY_MODE`:
   - `ram`: short memory, tramite gli oggetti memoria di LangChain in RAM.
   - `cosmos`: long memory, persistita su **Azure Cosmos DB**.
6. **Estrazione parole chiave**: dato un prompt che descrive una posizione
   lavorativa, un modello AI ne estrae titolo, seniority e parole chiave,
   usate per interrogare il retrieval backend.
7. **Riepilogo risultati**, per ogni candidato trovato:
   - Posizione ricercata
   - Nome del candidato
   - Email (se presente nel documento)
   - Numero di telefono (se presente nel documento)
   - Nome del file PDF/DOCX trovato
   - Percorso dove si trova il file

## Chiavi di configurazione

Tutta la configurazione passa da variabili d'ambiente (file `.env`, vedi
`.env.example`). Le due chiavi "di modalità" principali sono:

| Variabile        | Valori          | Effetto                                             |
|-------------------|-----------------|------------------------------------------------------|
| `RETRIEVAL_MODE`  | `local` / `azure` | Sceglie ChromaDB+filesystem oppure Azure AI Search+Blob Storage |
| `MEMORY_MODE`     | `ram` / `cosmos`  | Sceglie memoria in RAM oppure Azure Cosmos DB        |
| `AZURE_OPENAI_USE_ENTRA_ID` | `true` / `false` | Autenticazione ad Azure OpenAI via Microsoft Entra ID oppure via API key |

Il provider LLM è **esclusivamente Azure OpenAI** (`langchain_openai.AzureChatOpenAI` /
`AzureOpenAIEmbeddings`), coerente con il resto dello stack Azure (AI Search,
Blob Storage, Cosmos DB).

## Installazione

Requisiti: Python 3.11+

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Valorizzare almeno AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_CHAT_DEPLOYMENT,
# AZURE_OPENAI_EMBEDDING_DEPLOYMENT e AZURE_OPENAI_API_KEY
# (oppure AZURE_OPENAI_USE_ENTRA_ID=true per l'autenticazione Entra ID)
```

## Avvio

```bash
uvicorn app.main:app --reload
```

L'API sarà disponibile su `http://localhost:8000`.
Documentazione interattiva (Swagger UI): `http://localhost:8000/docs`.

## Logging

Per impostazione predefinita i log vengono scritti solo su console (stdout).
Per salvarli anche su file, con rotazione automatica:

```env
LOG_TO_FILE=true
LOG_FILE_PATH=./logs/app.log
LOG_FILE_MAX_BYTES=10485760   # 10 MB per file prima della rotazione
LOG_FILE_BACKUP_COUNT=5       # numero di file storici mantenuti
```

Il file ruota automaticamente al raggiungimento di `LOG_FILE_MAX_BYTES`,
mantenendo al massimo `LOG_FILE_BACKUP_COUNT` file precedenti (es.
`app.log`, `app.log.1`, `app.log.2`, ...), evitando crescita illimitata su
disco. La cartella dei log viene creata automaticamente se non esiste ed è
esclusa da Git (vedi `.gitignore`). In deployment containerizzati, montare
`LOG_FILE_PATH` su un volume persistente se si vuole conservare lo storico
oltre il ciclo di vita del container.

## Endpoint API

Tutti gli endpoint sono sotto il prefisso `/api/v1`.

### `GET /api/v1/health`
Stato del servizio e modalità attive (retrieval/memoria).

### `POST /api/v1/upload`
Carica uno o più CV (`multipart/form-data`, campo `files`). Accetta solo
`.pdf` e `.docx`. Per ogni file: salva, estrae il testo, individua nome /
email / telefono con euristiche dedicate, indicizza nel retrieval backend
attivo.

**Re-indicizzazione conservativa**: se viene ricaricato un file con lo
stesso nome di uno già presente, l'hash del contenuto viene ricalcolato e
confrontato con quello indicizzato in precedenza:

| Condizione | Comportamento | `status` restituito |
|---|---|---|
| Nome file mai visto | Indicizzazione normale | `indexed` |
| Stesso nome, contenuto **invariato** | Nessuna azione (upload non effettuato, nessun costo embedding) | `unchanged` |
| Stesso nome, contenuto **cambiato** | Cancellati tutti i chunk precedenti, poi reindicizzato da zero | `reindexed` |
| Validazione/parsing fallito | Nessuna azione | `error` |

Risposta:
```json
{
  "total_files": 2,
  "indexed": 1,
  "reindexed": 1,
  "unchanged": 0,
  "failed": 0,
  "results": [ { "filename": "...", "status": "indexed", "...": "..." } ]
}
```

### `POST /api/v1/search`
```json
{
  "job_description": "Cerchiamo un Senior Backend Developer Python con esperienza in FastAPI e Azure...",
  "top_k": 8
}
```
Risposta:
```json
{
  "position_searched": "Senior Backend Developer Python",
  "keywords_used": ["Python", "FastAPI", "Azure", "REST API", "..."],
  "total_matches": 3,
  "candidates": [
    {
      "position_searched": "Senior Backend Developer Python",
      "candidate_name": "Mario Rossi",
      "email": "mario.rossi@example.com",
      "phone": "+39 333 1234567",
      "filename": "Mario_Rossi_CV.pdf",
      "filepath": "/data/uploads/Mario_Rossi_CV_ab12cd34.pdf",
      "relevance_score": 0.87,
      "matched_snippet": "..."
    }
  ]
}
```

### `POST /api/v1/chat`
```json
{
  "session_id": "recruiter-123",
  "message": "Ho bisogno di un profilo Data Engineer con esperienza in Spark e Azure Databricks"
}
```
Il chatbot mantiene la memoria della conversazione per `session_id`
(in RAM o su Cosmos DB, a seconda di `MEMORY_MODE`) e, se il messaggio
descrive una posizione lavorativa, esegue anche la ricerca dei CV
pertinenti includendola nella risposta.

## Struttura del progetto

```
resume_search_app/
├── app/
│   ├── main.py                     # Entrypoint FastAPI
│   ├── config.py                   # Impostazioni centralizzate (chiavi di modalità)
│   ├── core/
│   │   ├── logging_config.py       # Logging strutturato
│   │   └── exceptions.py           # Eccezioni di dominio + exception handler
│   ├── models/
│   │   └── schemas.py              # Schemi Pydantic richieste/risposte
│   ├── services/
│   │   ├── document_parser.py      # Estrazione testo da PDF/DOCX
│   │   ├── entity_extractor.py     # Estrazione nome/email/telefono
│   │   ├── llm_factory.py          # Factory modelli chat/embedding (Azure OpenAI, API key o Entra ID)
│   │   ├── keyword_extractor.py    # Estrazione parole chiave (LLM strutturato)
│   │   ├── upload_service.py       # Orchestrazione upload -> indicizzazione
│   │   ├── resume_search_service.py# Orchestrazione ricerca CV
│   │   ├── chat_service.py         # Chatbot con memoria
│   │   ├── retrieval/
│   │   │   ├── base.py             # Interfaccia RetrievalBackend
│   │   │   ├── chroma_retrieval.py # Implementazione ChromaDB locale
│   │   │   ├── azure_search_retrieval.py # Implementazione Azure AI Search
│   │   │   └── factory.py          # Strategy: sceglie backend da RETRIEVAL_MODE
│   │   └── memory/
│   │       ├── base.py             # Interfaccia MemoryBackend
│   │       ├── ram_memory.py       # Implementazione short memory (RAM)
│   │       ├── cosmos_memory.py    # Implementazione long memory (Cosmos DB)
│   │       └── factory.py          # Strategy: sceglie backend da MEMORY_MODE
│   ├── storage/
│   │   ├── base.py                 # Interfaccia StorageBackend
│   │   ├── local_storage.py        # Deposito su filesystem locale
│   │   ├── azure_storage.py        # Deposito su Azure Blob Storage
│   │   └── storage_factory.py      # Strategy: sceglie backend da RETRIEVAL_MODE
│   └── api/
│       ├── routes_upload.py
│       ├── routes_search.py
│       ├── routes_chat.py
│       └── routes_health.py
├── data/
│   ├── uploads/                    # Deposito locale dei CV (modalità local)
│   └── chroma_db/                  # Persistenza ChromaDB (modalità local)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Note di design enterprise

- **Strategy Pattern** per retrieval, memoria e storage: ogni backend
  implementa un'interfaccia astratta comune; il resto del codice dipende
  solo dall'interfaccia, mai dall'implementazione concreta. Cambiare
  provider è questione di una variabile d'ambiente.
- **Configurazione centralizzata e validata** (`pydantic-settings`), nessun
  valore hard-coded nel codice di business.
- **Gestione errori tipizzata**: eccezioni di dominio (`AppError` e
  sottoclassi) mappate su risposte HTTP consistenti tramite exception
  handler globali, con logging strutturato di ogni errore.
- **Elaborazione resiliente in batch**: nell'upload multiplo, il
  fallimento di un singolo file non interrompe gli altri; ogni file
  riporta il proprio stato (`indexed` / `error`).
- **Separazione dei layer**: API (routing/validazione HTTP) → Services
  (logica di business, testabile senza FastAPI) → Retrieval/Memory/Storage
  (integrazioni esterne dietro interfaccia).
- **Deduplica dei risultati**: poiché ogni CV è indicizzato a chunk, i
  risultati di ricerca vengono deduplicati per file sorgente mantenendo
  il punteggio di rilevanza migliore.
- **Idempotenza sull'upload**: id di chunk e manifest deterministici
  (derivati dal nome file) permettono di rilevare se un file ricaricato è
  identico (skip) o cambiato (cancellazione + re-indicizzazione completa),
  evitando duplicati nei risultati di ricerca e chiamate embedding inutili.

