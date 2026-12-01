# BhashaSetu

A Cross-Lingual Retrieval-Augmented Generation System for Question Answering over Indian-Language Documents.

BhashaSetu enables users to upload PDF documents and ask questions in English, Hindi and Hinglish. The system combines multilingual semantic retrieval, lexical search, query expansion, cross-encoder reranking and grounded answer generation with document-level citations.

## Features

- English, Hindi and Hinglish question answering.
- PDF upload, indexing, retrieval and document management.
- Hybrid native PDF extraction and Tesseract OCR.
- Multilingual semantic search using sentence embeddings.
- BM25 lexical retrieval.
- Reciprocal Rank Fusion (RRF).
- Cross-encoder reranking.
- Multilingual query expansion.
- Gemini-powered grounded answer generation.
- Source citations with physical PDF page numbers.
- Insufficient-evidence abstention.
- Offline lexical retrieval without an LLM API.
- Interactive React interface with retrieval traces.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Uvicorn |
| PDF extraction | PyPDF, PyMuPDF |
| OCR | Tesseract, pytesseract, Pillow |
| Embedding model | paraphrase-multilingual-MiniLM-L12-v2 |
| Vector database | ChromaDB |
| Lexical retrieval | BM25 |
| Rank fusion | Reciprocal Rank Fusion |
| Reranker | mmarco-mMiniLMv2-L12-H384-v1 |
| Answer generation | Gemini |
| Testing | Pytest |
| Statistical analysis | Bootstrap confidence intervals and paired permutation tests |

## System Architecture

```mermaid
flowchart TD
    A[PDF Documents] --> B[PDF Validation]
    B --> C[Hybrid Text Extraction and OCR]
    C --> D[Text Normalization]
    D --> E[Document Chunking]
    E --> F[Multilingual Embeddings]
    E --> G[BM25 Index]
    F --> H[ChromaDB]

    Q[User Question] --> I[Query Expansion]
    I --> J[Dense Retrieval]
    I --> K[Sparse Retrieval]
    H --> J
    G --> K
    J --> L[Reciprocal Rank Fusion]
    K --> L
    L --> M[Cross-Encoder Reranking]
    M --> N[Top-K Evidence]
    N --> O[Gemini Answer Generation]
    O --> P[Citation Validation]
    P --> R[Answer and Sources]
```

The full retrieval pipeline uses semantic and lexical retrieval to identify relevant document passages before generating an answer.

Offline mode uses BM25 to return matching evidence without neural retrieval or answer generation.

## Project Structure

```text
BhashaSetu/
├── backend/
│   ├── src/
│   ├── scripts/
│   ├── tests/
│   ├── eval/
│   ├── samples/
│   ├── requirements.txt
│   ├── requirements-lite.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
├── evaluation/
│   ├── documents/
│   ├── dataset/
│   ├── indexes/
│   ├── cache/
│   ├── scripts/
│   ├── tests/
│   ├── reviews/
│   ├── backups/
│   └── results/
├── docs/
├── research/
├── artifacts/
├── setup.bat
├── start.bat
└── README.md
```

Research data, runtime indexes, installed dependencies and generated release archives may be distributed separately from the application source.

## Installation

### Prerequisites

- Windows
- Python 3.13 (verified with Python 3.13.7)
- Node.js LTS and npm for rebuilding the frontend
- Tesseract OCR with English and Hindi language data
- Internet access for initial dependency and model downloads
- Gemini API key for full answer generation

Fresh installation using the pinned dependency versions must be verified on the target environment.

### Offline Mode

From the project root:

```powershell
.\setup.bat
.\start.bat
```

Open:

```text
http://127.0.0.1:8000
```

Offline mode provides lexical evidence retrieval without requiring a Gemini API key.

### Full Multilingual RAG Mode

Install the full dependencies:

```powershell
.\setup.bat full
```

Configure `backend/.env` using `backend/.env.example` as the template.

```env
GEMINI_API_KEY=YOUR_API_KEY
GEMINI_MODEL=gemini-3.1-flash-lite
GEMINI_TRANSPORT=rest
PDF_EXTRACTION_MODE=hybrid
```

Start the application:

```powershell
.\start.bat full
```

Select Full Multilingual RAG in the interface and index the uploaded documents before querying.

Never commit API keys or private environment files.

### OCR Configuration

Install Tesseract OCR and ensure English and Hindi language data are available.

```powershell
tesseract --version
tesseract --list-langs
```

The evaluated hybrid extraction configuration uses 400 DPI, page segmentation mode 3 and English/Hindi OCR language data.

The Tesseract executable path can be configured through `TESSERACT_PATH` in the backend environment.

## Usage

1. Start the application.
2. Upload PDF documents.
3. Select offline or full multilingual RAG mode.
4. Index the knowledge base.
5. Enter a question in English, Hindi or Hinglish.
6. Select the desired answer language.
7. Inspect the returned answer, source passages and PDF page references.

The `backend/samples/` directory contains explicitly synthetic demonstration documents.

## Research Evaluation

The experimental evaluation uses a corpus of ten unique Indian-document PDFs.

| Parameter | Value |
|---|---:|
| English documents | 5 |
| Hindi documents | 5 |
| Total documents | 10 |
| Physical PDF pages | 309 |
| Base questions | 30 |
| English queries | 30 |
| Hindi queries | 30 |
| Hinglish queries | 30 |
| Total query variants | 90 |
| Answerable variants | 87 |
| Unanswerable variants | 3 |
| Retrieval configurations | 8 |
| Retrieval evaluation records | 720 |
| Generation configurations | 4 |
| Final generation responses | 360 |
| Semantic evaluation records | 360 |

The three language variants of each base question are related observations rather than independent questions.

### Retrieval Results

| Experiment | Configuration | Hit@5 | Annotated Recall@5 | MRR@5 |
|---|---|---:|---:|---:|
| EXP01 | Native BM25 | 59.77% | 36.44% | 0.4511 |
| EXP02 | Hybrid OCR BM25 | 77.01% | 46.21% | 0.5718 |
| EXP03 | Dense retrieval | 59.77% | 46.74% | 0.4479 |
| EXP04 | Dense + BM25 + RRF | 73.56% | 51.53% | 0.4632 |
| EXP05 | Hybrid retrieval + reranking | 86.21% | 71.46% | 0.7571 |
| EXP06 | Hybrid retrieval + expansion | 78.16% | 57.09% | 0.5330 |
| EXP07 | Full pipeline with hybrid OCR | 88.51% | 75.13% | 0.7575 |
| EXP08 | Full pipeline with native extraction | 82.76% | 54.79% | 0.6259 |

EXP03–EXP07 use the hybrid extraction index. Retrieval quality metrics are calculated over the 87 answerable query variants.

### Generation Results

| Configuration | Correctness | Completeness | Faithfulness |
|---|---:|---:|---:|
| GEN01 – BM25 baseline | 76.44% | 70.69% | 98.53% |
| GEN02 – Hybrid retrieval | 72.41% | 67.24% | 99.25% |
| GEN03 – Reranked retrieval | 86.78% | 82.18% | 99.38% |
| GEN04 – Full pipeline | 85.06% | 80.46% | 98.15% |

Correctness and completeness represent normalized semantic review scores, not exact-match accuracy. Faithfulness is evaluated on substantive answers against the retrieved evidence.

Semantic evaluation was performed using an AI-assisted blinded review procedure, not independent human annotation.

The initial generation run encountered provider failures. Failed responses were subsequently recovered using the same frozen retrieval evidence. Generation latency comparisons are therefore subject to temporal and provider-related confounding.

### Key Findings

- Hybrid OCR improved BM25 Hit@5 from 59.77% to 77.01%.
- Hindi BM25 Hit@5 improved from 20.69% to 72.41%.
- Cross-encoder reranking improved retrieval ranking quality.
- The full retrieval pipeline achieved the highest overall Hit@5 and annotated Recall@5.
- GEN03 achieved the highest observed generation correctness and completeness.
- The statistical analysis supports selected OCR and reranking improvements, but does not establish significant improvements from query expansion after multiple-comparison correction.
- Complete multi-document evidence retrieval remains a limitation.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Application health and configuration |
| GET | `/api/documents` | List uploaded documents |
| POST | `/api/upload` | Upload PDF documents |
| POST | `/api/index` | Build the document index |
| POST | `/api/query` | Retrieve evidence or generate answers |
| GET | `/api/documents/{name}` | Download a document |
| DELETE | `/api/documents/{name}` | Delete a document |
| GET | `/docs` | Interactive API documentation |
| GET | `/demo` | Backup application interface |

## Development

Start the frontend development server:

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

The frontend development server runs on port 5173 and proxies API requests to port 8000 by default.

Build the production frontend:

```powershell
npm --prefix frontend run build
```

## Testing

Install development dependencies:

```powershell
python -m pip install -r backend/requirements-dev.txt
```

Run automated tests:

```powershell
python -m pytest backend/tests evaluation/tests -q
```

Latest verified result:

```text
85 passed, 1 warning
```

The warning concerns a Starlette TestClient dependency deprecation.

The frontend production build and TypeScript unused-declaration checks also passed.

## Application Packaging

Build the frontend before creating the application release.

```powershell
npm --prefix frontend run build
python backend/scripts/package_project.py
python backend/scripts/verify_release.py
```

The application archive is generated at:

```text
artifacts/BhashaSetu_Application.zip
```

Release verification covers archive integrity, isolated offline startup, PDF upload, indexing, English/Hindi retrieval, document download and deletion.

The application archive excludes private credentials, installed dependencies, runtime uploads and experimental indexes.

## Documentation

- [Backend documentation](backend/README.md)
- [Frontend documentation](frontend/README.md)
- [System architecture](docs/ARCHITECTURE.md)
- [Installation and demonstration guide](docs/ETE_GUIDE.md)
- [Research methodology and findings](docs/RESEARCH.md)
- [Research methodology and results](docs/RESEARCH.md)

Research files may require the separate evaluation workspace.

## Limitations

- OCR may introduce incorrect characters, numbers and words.
- Retrieval can miss relevant passages or complete multi-document evidence.
- Citation existence validation does not guarantee semantic support.
- Query expansion may introduce semantic drift.
- Full RAG depends on model availability, network connectivity and Gemini quota.
- The benchmark is limited to ten documents and thirty underlying questions.
- Semantic review has not been independently validated by human reviewers.
- Fresh-install compatibility and full RAG testing of the extracted release require separate verification.
- The application is designed for local use and does not provide production authentication or tenant isolation.

## Academic Project

Developed as a B.Tech Computer Science and Engineering research project at Galgotias University.

The project investigates multilingual document retrieval, OCR-assisted extraction and grounded question answering for English, Hindi and Hinglish users.