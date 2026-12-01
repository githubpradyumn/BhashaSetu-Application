# BhashaSetu System Architecture

## 1. Architecture Overview

BhashaSetu follows a modular client-server architecture for multilingual document retrieval and grounded question answering.

The system consists of a React frontend, FastAPI backend, PDF processing pipeline, retrieval subsystem and answer generation subsystem.

```mermaid
flowchart TD
    U[User] --> UI[React Frontend]
    UI --> API[FastAPI Backend]

    API --> UP[Document Upload]
    UP --> V[PDF Validation]
    V --> EX[Hybrid PDF Extraction]
    EX --> NT[Native Text Extraction]
    EX --> OCR[Tesseract OCR]
    NT --> N[Text Normalization]
    OCR --> N
    N --> C[Document Chunking]

    C --> JS[JSON Corpus Snapshot]
    C --> EM[Multilingual Embeddings]
    EM --> DB[ChromaDB]

    API --> Q[Question Processing]
    Q --> QE[Optional Query Expansion]
    QE --> DR[Dense Retrieval]
    QE --> SR[BM25 Retrieval]

    DB --> DR
    JS --> SR

    DR --> RRF[Reciprocal Rank Fusion]
    SR --> RRF
    RRF --> CE[Optional Cross-Encoder Reranking]
    CE --> EV[Top-K Evidence]

    EV --> LLM[Gemini Generation]
    LLM --> CV[Citation Validation]
    CV --> API
    API --> UI
```

## 2. Presentation Layer

The frontend is implemented using React, TypeScript, Vite and Tailwind CSS.

Its responsibilities include:

- Document upload and deletion.
- Indexing controls.
- Retrieval mode selection.
- Multilingual question input.
- Answer-language selection.
- Answer rendering.
- Source and citation display.
- Retrieval trace visualization.
- Application status and error notifications.

The frontend communicates with the backend through REST endpoints.

During development, Vite runs on port 5173 and proxies API requests to port 8000.

In production, FastAPI serves the compiled React application from the same origin.

## 3. Backend Layer

FastAPI manages HTTP requests, document operations, retrieval and generation.

| Module | Responsibility |
|---|---|
| api.py | REST API and frontend serving |
| config.py | Environment and configuration management |
| pdf_extractor.py | Native PDF extraction and OCR |
| ingest.py | Document processing and index construction |
| retrieve.py | Sparse and dense retrieval, fusion and reranking |
| query_expansion.py | Query reformulation and caching |
| pipeline.py | Retrieval and generation orchestration |
| llm.py | Gemini provider communication |
| citations.py | Citation validation |
| query.py | Command-line querying |

## 4. Document Ingestion Pipeline

```mermaid
flowchart LR
    A[PDF] --> B[Validation]
    B --> C[Page Extraction]
    C --> D[Normalization]
    D --> E[Chunking]
    E --> F[Corpus Snapshot]
    E --> G[Embedding Generation]
    G --> H[ChromaDB]
```

### PDF Validation

Uploaded documents are checked for supported format, file size, filename safety and readability.

Default limits are 20 MB per uploaded PDF and 500 physical pages per PDF.

### Hybrid Extraction

The extraction subsystem supports native and hybrid modes.

Native extraction reads the embedded PDF text layer.

Hybrid extraction combines native text extraction with OCR processing, including OCR handling for Hindi documents and pages with insufficient or unreliable extracted text.

PyPDF provides native extraction. PyMuPDF renders pages for OCR. Pillow and pytesseract support Tesseract integration.

The evaluated OCR settings are 400 DPI, page segmentation mode 3 and Hindi/English language data.

Extraction warnings and review flags identify potentially unreliable text.

### Normalization and Chunking

Extracted text is normalized before indexing.

Documents are divided into chunks using:

- Chunk size: 800 characters.
- Chunk overlap: 150 characters.

Each chunk retains source document information, physical PDF page number and a content-dependent identifier.

Character length is not equivalent to model token length.

## 5. Storage Layer

The application uses local PDF storage, JSON corpus snapshots and ChromaDB.

The JSON snapshot contains authoritative chunk text and metadata.

ChromaDB stores dense embeddings and associated identifiers.

Document content hashes support duplicate detection and index consistency checks.

Index updates are published after successful construction. Failed construction should not replace the active valid index.

The research evaluation uses separate native and hybrid indexes to prevent interference with normal application uploads.

## 6. Retrieval Subsystem

### BM25

BM25 performs lexical retrieval using term frequency, inverse document frequency and document-length normalization.

It is particularly useful for exact terms, names and numerical expressions.

The implementation uses Unicode-aware tokenization and BM25Okapi.

### Dense Retrieval

Dense retrieval uses the pretrained multilingual sentence-transformer model:

```text
sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```

The model produces 384-dimensional embeddings.

Cosine similarity measures semantic similarity between question and document embeddings.

### Reciprocal Rank Fusion

Dense and sparse ranked lists are combined using Reciprocal Rank Fusion.

```text
RRF(d) = sum(1 / (k + rank_i(d)))
```

The default fusion constant is 60.

Ranked lists from the original question and available query variants are fused globally.

This avoids directly combining incompatible BM25 and vector similarity score scales.

### Cross-Encoder Reranking

The reranker uses:

```text
cross-encoder/mmarco-mMiniLMv2-L12-H384-v1
```

It jointly processes question-passage pairs to estimate relevance.

Reranking is applied to a candidate shortlist rather than the entire corpus.

The final evidence set contains up to five chunks under the evaluated configuration.

## 7. Query Expansion

Query expansion produces alternative formulations of the original question.

The configured default generates three additional variants.

The original question is retained.

Expansion aims to improve multilingual lexical and semantic retrieval while preserving the original information need.

Successful expansions are cached to reduce repeated provider requests.

Research experiments use a separately verified cache in strict cache-only mode.

Normal application usage must not overwrite the frozen research cache.

Query expansion can introduce semantic drift and does not guarantee improved retrieval.

## 8. Answer Generation

The selected evidence is provided to Gemini together with the question and answer-language instructions.

The default configured model is:

```text
gemini-3.1-flash-lite
```

REST is the default transport. The Google GenAI SDK is available as an optional transport.

The generation prompt requests evidence-grounded answers, source citations and abstention when the supplied evidence is insufficient.

Provider communication includes configurable timeouts and bounded retries for transient failures.

Provider failures are distinct from valid insufficient-evidence abstentions.

## 9. Citation Validation

Retrieved evidence chunks receive source identifiers such as `[S1]` and `[S2]`.

Generated citation identifiers are checked against the available evidence and source document/page information.

The application displays source passages and links to physical PDF pages.

Citation existence validation does not establish that every generated claim is semantically supported.

Semantic citation correctness is evaluated separately in the research workflow.

## 10. Execution Modes

### Offline Mode

```mermaid
flowchart LR
    A[Question] --> B[BM25]
    B --> C[Matching Evidence]
    C --> D[Frontend]
```

Offline mode does not require neural model inference or Gemini generation.

It returns lexical evidence rather than generated answers or translations.

OCR may still be required during document ingestion.

### Full Multilingual RAG Mode

```mermaid
flowchart LR
    A[Question] --> B[Query Expansion]
    B --> C[Dense and Sparse Retrieval]
    C --> D[Rank Fusion]
    D --> E[Reranking]
    E --> F[Evidence]
    F --> G[Generation]
    G --> H[Citation Validation]
    H --> I[Answer]
```

Expansion and reranking can be controlled through the supported retrieval settings.

Full mode requires compatible neural dependencies and a dense index.

Generated answers require working Gemini access.

## 11. Retrieval Configurations

| Configuration | Components |
|---|---|
| S | BM25 |
| A | Dense retrieval |
| B | Dense + BM25 + RRF |
| C | B + reranking |
| D | C + query expansion |
| E | B + query expansion |

These configurations support controlled experimental comparisons.

## 12. API Contracts

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Health, configuration and model status |
| GET | /api/documents | List documents and index status |
| POST | /api/upload | Upload PDF documents |
| POST | /api/index | Construct document index |
| POST | /api/query | Retrieve evidence or generate answers |
| GET | /api/documents/{name} | Download a PDF |
| DELETE | /api/documents/{name} | Delete a PDF |
| GET | /docs | Interactive API documentation |
| GET | /demo | Backup interface |

### Example Query

```json
{
  "question": "What is the objective of Chandrayaan-3?",
  "mode": "full",
  "answer_language": "English",
  "use_expansion": true,
  "use_reranker": true
}
```

The query response can include answers, retrieved evidence, citations, warnings, model information, retrieval traces and timing measurements.

Supported answer-language settings include auto, English, Hindi and Hinglish.

## 13. Configuration Management

The backend loads local environment settings from `backend/.env`.

Shell environment variables take precedence.

The public `.env.example` provides configuration templates without private credentials.

Configuration includes:

- Retrieval model names and optional revisions.
- Chunk size and overlap.
- Retrieval candidate limits.
- OCR parameters.
- Gemini transport and model.
- Provider timeout and retry settings.
- Query expansion cache controls.
- Application port.

## 14. Index Lifecycle

Documents must be indexed before querying.

Changes to the document collection can invalidate the active index.

Offline indexing does not generate dense embeddings. Full neural retrieval requires a compatible dense index.

Content-dependent chunk identifiers support index consistency and embedding reuse.

Physical PDF page numbers are preserved throughout ingestion and retrieval.

Run only one API worker. Stop the API before performing separate command-line indexing against the same storage directory.

## 15. Research Architecture

The research evaluation is isolated from normal application usage.

It contains:

- A fixed ten-document corpus.
- Native and hybrid OCR indexes.
- Ninety multilingual benchmark queries.
- Verified query expansion caches.
- Eight retrieval experiment configurations.
- Four generation experiment configurations.
- Frozen retrieval evidence.
- Semantic evaluation records.
- Statistical analysis outputs.
- SHA256-based input integrity verification.

Generation evaluation reuses recorded retrieval evidence rather than rerunning retrieval.

Provider recovery preserves original successful responses and separately records recovered responses.

## 16. Security and Operational Boundaries

The application is intended for local execution.

The API binds to the loopback interface by default.

Private provider credentials remain in the backend environment.

User documents, private environment files and runtime indexes are excluded from the application release.

Authentication, authorization, tenant isolation and public production deployment are outside the current implementation.

## 17. Architectural Limitations

- OCR may produce incorrect characters and numerical values.
- Multilingual embedding alignment is imperfect.
- BM25 does not inherently bridge different scripts.
- Reranking increases computational cost.
- Query expansion may alter the original information need.
- Relevant evidence may be missed.
- Multi-document evidence coverage is not guaranteed.
- Citation validation does not prove semantic correctness.
- Generation depends on provider availability and quota.
- The current evaluation does not establish production-scale throughput.