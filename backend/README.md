# BhashaSetu Backend

The BhashaSetu backend is a FastAPI-based multilingual document retrieval and question-answering service supporting English, Hindi and Hinglish.

It handles PDF processing, OCR, document indexing, multilingual retrieval, grounded answer generation and citation validation.

## Backend Structure

```text
backend/
├── src/
│   ├── api.py
│   ├── app.py
│   ├── citations.py
│   ├── config.py
│   ├── ingest.py
│   ├── llm.py
│   ├── pdf_extractor.py
│   ├── pipeline.py
│   ├── query.py
│   ├── query_expansion.py
│   ├── retrieve.py
│   └── demo.html
├── scripts/
├── tests/
├── eval/
├── samples/
├── .env.example
├── requirements.txt
├── requirements-lite.txt
└── requirements-dev.txt
```

## Backend Modules

| Module | Responsibility |
|---|---|
| api.py | REST endpoints and frontend serving |
| config.py | Environment variables and application configuration |
| pdf_extractor.py | Native PDF extraction and OCR |
| ingest.py | Document processing, chunking and indexing |
| retrieve.py | BM25, dense retrieval, rank fusion and reranking |
| query_expansion.py | Multilingual query expansion and caching |
| pipeline.py | Retrieval and generation orchestration |
| llm.py | Gemini integration, timeout handling and retries |
| citations.py | Citation identifier and source validation |
| query.py | Command-line question answering |
| app.py | Legacy optional interface |
| demo.html | Backup browser interface |

The supported application interface is React, served through FastAPI in production.

## Installation

Run the following commands from the project root.

### Offline Mode

```powershell
.\setup.bat
.\start.bat
```

Offline mode performs BM25 lexical retrieval and returns relevant document passages without requiring an LLM API key.

### Full RAG Mode

```powershell
.\setup.bat full
```

Configure the local backend environment:

```powershell
if (-not (Test-Path backend/.env)) {
    Copy-Item backend/.env.example backend/.env
}
```

Set your Gemini API key in `backend/.env`.

```env
GEMINI_API_KEY=YOUR_API_KEY
GEMINI_MODEL=gemini-3.1-flash-lite
GEMINI_TRANSPORT=rest
```

Start the full application:

```powershell
.\start.bat full
```

The application is available at:

- Application: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Backup interface: http://127.0.0.1:8000/demo

Initial neural model downloads require internet access.

Fresh installation of the pinned dependencies should be verified on the target environment.

## PDF Extraction and OCR

BhashaSetu supports two extraction modes:

| Mode | Description |
|---|---|
| native | Extracts text using the PDF text layer |
| hybrid | Combines native extraction with OCR-based processing |

Hybrid extraction uses PyPDF, PyMuPDF, Pillow and Tesseract.

Install Tesseract with English and Hindi language data.

```powershell
tesseract --version
tesseract --list-langs
```

The required language identifiers are `eng` and `hin`.

Default OCR configuration:

```env
PDF_EXTRACTION_MODE=hybrid
OCR_DPI=400
OCR_PSM=3
OCR_MIN_CHARACTERS=50
OCR_MIN_CONFIDENCE=80
OCR_TIMEOUT=120
TESSERACT_PATH='C:\Program Files\Tesseract-OCR\tesseract.exe'
```

OCR confidence is a recognition-confidence indicator, not a measured text accuracy score. Extracted text may contain incorrect characters, words or numerical values.

## Retrieval Architecture

The full retrieval pipeline combines:

1. Multilingual query expansion.
2. Dense semantic retrieval.
3. BM25 lexical retrieval.
4. Reciprocal Rank Fusion.
5. Cross-encoder reranking.
6. Top-K evidence selection.
7. Grounded answer generation.
8. Citation validation.

### Models

| Component | Model |
|---|---|
| Embedding | sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 |
| Reranker | cross-encoder/mmarco-mMiniLMv2-L12-H384-v1 |
| Generation | gemini-3.1-flash-lite |
| Vector storage | ChromaDB |

### Retrieval Configurations

| Configuration | Components |
|---|---|
| S | BM25 |
| A | Dense retrieval |
| B | Dense + BM25 + RRF |
| C | B + reranking |
| D | C + query expansion |
| E | B + query expansion |

## Configuration

All environment settings are documented in `.env.example`.

| Parameter | Default |
|---|---:|
| CHUNK_SIZE | 800 |
| CHUNK_OVERLAP | 150 |
| EMBEDDING_BATCH_SIZE | 64 |
| TOP_K_DENSE | 20 |
| TOP_K_BM25 | 20 |
| TOP_K_FUSED | 15 |
| MAX_RERANK_CANDIDATES | 20 |
| TOP_K_RERANKED | 5 |
| RRF_K | 60 |
| NUM_QUERY_VARIANTS | 3 |
| MAX_OUTPUT_TOKENS | 2048 |
| MAX_UPLOAD_MB | 20 |
| MAX_PDF_PAGES | 500 |
| PORT | 8000 |

Environment variables supplied through the shell take precedence over values loaded from the backend `.env` file.

## Gemini Integration

REST is the default Gemini transport. The Google GenAI SDK is available as an optional transport.

```env
GEMINI_TRANSPORT=rest
GEMINI_CONNECT_TIMEOUT=10
GEMINI_READ_TIMEOUT=90
GEMINI_RETRIES=3
GEMINI_RETRY_BASE_DELAY=2
GEMINI_RETRY_MAX_DELAY=30
```

The backend implements bounded retries for transient provider failures.

Provider availability depends on API credentials, model access, network connectivity and quota.

Run the provider diagnostic from the project root:

```powershell
python backend/scripts/provider_diagnostic.py
```

A configured API key alone does not establish successful generation.

## Query Expansion Cache

Query expansion results can be cached to reduce repeated provider requests.

```env
QUERY_EXPANSION_CACHE_ONLY=false
QUERY_EXPANSION_ATTEMPTS=3
```

Research experiments use a separate verified expansion cache and strict cache-only execution to avoid changing the experimental inputs.

The verified research cache must not be overwritten by normal application usage.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Health and configuration |
| GET | /api/documents | List documents |
| POST | /api/upload | Upload PDFs |
| POST | /api/index | Index documents |
| POST | /api/query | Question answering |
| GET | /api/documents/{name} | Download PDF |
| DELETE | /api/documents/{name} | Delete PDF |

### Example Query Request

```json
{
  "question": "How many books may students borrow?",
  "mode": "offline",
  "answer_language": "English"
}
```

Supported answer-language settings include auto, English, Hindi and Hinglish.

Offline mode returns retrieved evidence rather than generated translations or answers.

Full mode can return generated answers, source passages, citations, warnings and retrieval traces.

## Document Management

Uploaded documents are stored locally.

Documents must be indexed before they can be queried. Changes to the document collection may require reindexing.

Offline indexing does not generate dense embeddings. Reindex in full mode before performing neural retrieval.

Physical PDF page numbers are preserved in source metadata.

Run only one API worker. Stop the API before performing separate command-line indexing against the same data directory.

## Testing

Install development dependencies:

```powershell
python -m pip install -r backend/requirements-dev.txt
```

Run backend and evaluation tests:

```powershell
python -m pytest backend/tests evaluation/tests -q
```

Latest verified result:

```text
85 passed, 1 warning
```

The warning concerns a Starlette TestClient dependency deprecation.

## Release Packaging

Build the frontend from the project root:

```powershell
npm --prefix frontend run build
```

Create and verify the application archive:

```powershell
python backend/scripts/package_project.py
python backend/scripts/verify_release.py
```

The generated archive is:

```text
artifacts/BhashaSetu_Application.zip
```

The extracted application has passed isolated offline startup, document upload, indexing, English/Hindi retrieval, download and deletion checks using the existing installed dependencies.

Fresh installation and full RAG generation from the extracted release require separate verification.

## Security and Limitations

- Keep Gemini credentials in the private backend `.env`.
- Never expose provider credentials through frontend environment variables.
- Citation validation checks identifiers and source existence, not guaranteed semantic correctness.
- OCR and multilingual retrieval can produce errors.
- Generation failures must not be interpreted as correct abstentions.
- The application is intended for local use.
- Authentication, tenant isolation and production-scale deployment are outside the current implementation.

## Related Documentation

- [Project overview](../README.md)
- [System architecture](../docs/ARCHITECTURE.md)
- [Installation and demonstration](../docs/ETE_GUIDE.md)
- [Research methodology and results](../docs/RESEARCH.md)