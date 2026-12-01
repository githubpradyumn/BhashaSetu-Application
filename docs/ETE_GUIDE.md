# BhashaSetu End-to-End Execution Guide

## 1. Introduction

This guide describes how to install, configure, execute, demonstrate and verify the BhashaSetu application.

BhashaSetu supports two execution modes:

- Offline lexical retrieval.
- Full multilingual retrieval-augmented generation.

## 2. Prerequisites

| Requirement | Purpose |
|---|---|
| Windows | Supported batch-script execution environment |
| Python 3.13 | Backend setup; verified with Python 3.13.7 |
| Node.js LTS | Frontend development and rebuilding |
| npm | Frontend dependency management |
| Tesseract OCR | Scanned and unreliable PDF text extraction |
| English and Hindi OCR data | Multilingual document processing |
| Gemini API key | Full answer generation |
| Internet connection | Initial model downloads and provider requests |

Fresh installation of the pinned dependencies must be verified on the target machine.

## 3. Project Setup

Open PowerShell or the VS Code terminal in the project root.

```powershell
cd D:\BhashaSetu
```

### Offline Installation

```powershell
.\setup.bat
```

### Full Installation

```powershell
.\setup.bat full
```

Activate the virtual environment when running Python commands manually.

```powershell
.\.venv\Scripts\Activate.ps1
```

Check the installed dependencies:

```powershell
python --version
python -m pip check
```

## 4. OCR Setup

Install Tesseract OCR with English and Hindi language data.

Verify the installation:

```powershell
tesseract --version
tesseract --list-langs
```

The language list should include:

```text
eng
hin
```

If Tesseract is not available through PATH, configure its executable path in `backend/.env`.

```env
TESSERACT_PATH='C:\Program Files\Tesseract-OCR\tesseract.exe'
PDF_EXTRACTION_MODE=hybrid
OCR_DPI=400
OCR_PSM=3
OCR_MIN_CHARACTERS=50
OCR_MIN_CONFIDENCE=80
OCR_TIMEOUT=120
```

Verify Python integration:

```powershell
python -c "import fitz, PIL, pytesseract; print('OCR dependencies available')"
```

OCR recognition confidence must not be interpreted as measured text accuracy.

## 5. Gemini Configuration

Create a local environment file if it does not already exist.

```powershell
if (-not (Test-Path backend/.env)) {
    Copy-Item backend/.env.example backend/.env
}
```

Configure the following values:

```env
GEMINI_API_KEY=YOUR_API_KEY
GEMINI_MODEL=gemini-3.1-flash-lite
GEMINI_TRANSPORT=rest
GEMINI_CONNECT_TIMEOUT=10
GEMINI_READ_TIMEOUT=90
GEMINI_RETRIES=3
GEMINI_RETRY_BASE_DELAY=2
GEMINI_RETRY_MAX_DELAY=30
QUERY_EXPANSION_CACHE_ONLY=false
```

Never commit the private `.env` file.

Run the provider diagnostic:

```powershell
python backend/scripts/provider_diagnostic.py
```

Successful model metadata retrieval does not necessarily establish successful text generation.

## 6. Start the Application

### Offline Mode

```powershell
.\start.bat
```

### Full Multilingual RAG Mode

```powershell
.\start.bat full
```

Open the application in a browser:

```text
http://127.0.0.1:8000
```

Additional interfaces:

| Interface | URL |
|---|---|
| Main application | http://127.0.0.1:8000 |
| API documentation | http://127.0.0.1:8000/docs |
| Backup interface | http://127.0.0.1:8000/demo |
| Health endpoint | http://127.0.0.1:8000/api/health |

## 7. Offline Demonstration

The project includes two synthetic demonstration documents under `backend/samples/`.

These documents are intended for functional testing rather than research evaluation.

### Demonstration Procedure

1. Start the application in offline mode.
2. Open the browser interface.
3. Upload the synthetic English and Hindi PDFs.
4. Select offline retrieval.
5. Build the document index.
6. Submit an English question.
7. Submit a Hindi question.
8. Inspect retrieved passages and physical PDF page references.

Offline mode returns lexical evidence without requiring Gemini generation.

It does not perform generated translation or full multilingual semantic reasoning.

## 8. Full RAG Demonstration

Start the application in full mode.

Upload suitable English and Hindi documents and build the full index.

The first indexing operation may require downloading pretrained embedding models.

The first reranked query may require downloading the cross-encoder model.

### Suggested Demonstration Questions

The following examples correspond to topics represented in the research corpus. Upload and index the relevant documents before using them.

| Language | Question |
|---|---|
| English | What is the school education structure proposed by NEP 2020? |
| Hindi | राष्ट्रीय शिक्षा नीति 2020 में विद्यालयी शिक्षा की संरचना क्या है? |
| Hinglish | NEP 2020 mein school education ka structure kya hai? |
| English | What is the ordinary response deadline under the RTI Act? |
| Hindi | सूचना का अधिकार अधिनियम के अंतर्गत सामान्य उत्तर देने की समय सीमा क्या है? |
| Hinglish | RTI Act mein information dene ki normal time limit kya hai? |

Inspect the answer, citations, evidence passages and retrieval traces.

Do not assume that every query will return a correct answer. Retrieval and OCR errors remain possible.

## 9. API Verification

With the application running, open a separate PowerShell terminal.

### Health Check

```powershell
Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/api/health"
```

### List Documents

```powershell
Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/api/documents"
```

### Query Example

```powershell
$body = @{
    question = "How many books may students borrow?"
    mode = "offline"
    answer_language = "English"
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/api/query" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

This example assumes the relevant synthetic demonstration document has been uploaded and indexed.

Use the interactive API documentation for the complete current request and response schemas.

## 10. Frontend Development

Install frontend dependencies:

```powershell
npm --prefix frontend ci
```

Start the development server:

```powershell
npm --prefix frontend run dev
```

Open:

```text
http://127.0.0.1:5173
```

The development server proxies API requests to the backend on port 8000.

Build the production frontend:

```powershell
npm --prefix frontend run build
```

Verify TypeScript:

```powershell
& ".\frontend\node_modules\.bin\tsc.cmd" `
    --project frontend/tsconfig.json `
    --noEmit `
    --noUnusedLocals `
    --noUnusedParameters
```

## 11. Automated Testing

Install development dependencies:

```powershell
python -m pip install -r backend/requirements-dev.txt
```

Run the regression suite:

```powershell
python -m pytest backend/tests evaluation/tests -q
```

The latest verified result during project refinement was:

```text
85 passed, 1 warning
```

The warning concerns a Starlette TestClient dependency deprecation.

## 12. Application Release

Build the production frontend:

```powershell
npm --prefix frontend run build
```

Generate the application archive:

```powershell
python backend/scripts/package_project.py
```

Verify the extracted release:

```powershell
python backend/scripts/verify_release.py
```

The release artifacts are generated under:

```text
artifacts/
├── BhashaSetu_Application.zip
└── BhashaSetu_Application.sha256
```

The verification report is stored under:

```text
backend/verification/release_smoke.json
```

Release verification covers:

- ZIP and manifest integrity.
- Isolated offline API startup.
- Text-only interface verification.
- React and backup interface availability.
- Synthetic PDF upload.
- Offline indexing.
- English and Hindi evidence retrieval.
- PDF download and deletion.

The verified release test uses existing installed dependencies. Fresh installation and full RAG generation require additional testing.

## 13. Research Evaluation

The research workspace is maintained separately from ordinary application usage.

Do not use the experimental native or hybrid indexes as writable application storage.

Do not overwrite the verified query expansion cache or frozen experimental inputs.

See `evaluation/README.md` for the experimental methodology, measured results and integrity verification procedure.

## 14. Troubleshooting

| Problem | Recommended action |
|---|---|
| Backend does not start | Check Python environment and dependencies |
| Port 8000 already in use | Stop the conflicting process or configure another port |
| Frontend cannot reach backend | Verify API startup and proxy configuration |
| PDF upload fails | Check format, file size and readability |
| OCR executable not found | Configure TESSERACT_PATH |
| Hindi OCR fails | Verify that the hin language data is installed |
| Dense retrieval unavailable | Install full dependencies and rebuild the full index |
| Gemini HTTP 429 | Check provider quota and rate limits |
| Gemini timeout or HTTP 503/504 | Check connectivity and provider availability |
| No relevant evidence | Verify document contents, extraction and indexing |
| Incorrect citations | Inspect retrieved evidence and source pages |
| Stale index | Rebuild after document changes |

Provider errors must not be treated as successful answers or valid abstentions.

## 15. Demonstration Checklist

- [ ] Backend starts successfully.
- [ ] React interface loads.
- [ ] Health endpoint responds.
- [ ] PDF upload succeeds.
- [ ] Document indexing succeeds.
- [ ] English retrieval works.
- [ ] Hindi retrieval works.
- [ ] Hinglish full-mode query is tested.
- [ ] Generated answers contain valid source references.
- [ ] Document download and deletion work.
- [ ] Application errors are handled appropriately.

## 16. Operational Boundaries

BhashaSetu is designed for local execution.

Do not expose the application directly to the public internet without implementing authentication, authorization and appropriate deployment security.

Keep private credentials, uploaded documents and runtime data outside public source-control history.