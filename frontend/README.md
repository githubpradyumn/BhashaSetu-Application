# BhashaSetu Frontend

The BhashaSetu frontend is a React and TypeScript application for multilingual document retrieval and question answering.

## Technology Stack

- React
- TypeScript
- Vite
- Tailwind CSS
- Lucide React
- React Markdown

## Features

- PDF upload and document management.
- Knowledge base indexing.
- English, Hindi and Hinglish questions.
- Offline evidence retrieval.
- Full multilingual RAG mode.
- Answer-language selection.
- Source citations and physical PDF page references.
- Expandable retrieval traces.
- Application status and error notifications.
- Light and dark themes.

## Source Structure

```text
frontend/
├── src/
│   ├── api/
│   │   └── client.ts
│   ├── components/
│   │   ├── ChatInput.tsx
│   │   ├── ChatMessage.tsx
│   │   ├── EmptyState.tsx
│   │   ├── Header.tsx
│   │   ├── QuerySettings.tsx
│   │   ├── Sidebar.tsx
│   │   ├── Toast.tsx
│   │   └── UserGuide.tsx
│   ├── types/
│   │   └── index.ts
│   ├── App.tsx
│   ├── index.css
│   ├── main.tsx
│   └── vite-env.d.ts
├── package.json
├── package-lock.json
├── vite.config.ts
├── tailwind.config.js
└── tsconfig.json
```

## Component Responsibilities

| Component | Purpose |
|---|---|
| App | Application state and API orchestration |
| Header | Navigation and application controls |
| Sidebar | Document upload, indexing and management |
| ChatInput | User question input |
| ChatMessage | Answer, evidence and citation display |
| QuerySettings | Retrieval and answer settings |
| EmptyState | Initial application interface |
| UserGuide | Application instructions |
| Toast | Operation notifications |
| API client | Backend communication |

## Development Setup

Install Node.js LTS and npm.

From the project root:

```powershell
npm --prefix frontend ci
```

Start the backend in a separate terminal:

```powershell
.\start.bat
```

Start the frontend development server:

```powershell
npm --prefix frontend run dev
```

Open:

```text
http://127.0.0.1:5173
```

The Vite development server proxies API requests to the backend on port 8000.

## Environment Configuration

Use `frontend/.env.example` as the template for local frontend configuration.

```env
VITE_API_BASE_URL=
```

Leave this value empty to use the default development proxy.

Gemini API keys must remain in the backend environment. Variables prefixed with `VITE_` may be exposed to browser clients and must not contain private credentials.

## Production Build

From the project root:

```powershell
npm --prefix frontend run build
```

The production files are generated in:

```text
frontend/dist/
```

Start the application:

```powershell
.\start.bat
```

Open:

```text
http://127.0.0.1:8000
```

FastAPI serves the production frontend and API from the same origin.

Node.js is not required to run the prebuilt frontend included in the application release.

## TypeScript Verification

Run the local TypeScript compiler:

```powershell
& ".\frontend\node_modules\.bin\tsc.cmd" `
    --project frontend/tsconfig.json `
    --noEmit `
    --noUnusedLocals `
    --noUnusedParameters
```

The production build and unused-declaration checks passed during project refinement.

## Application Usage

1. Upload PDF documents.
2. Select the retrieval mode.
3. Index the knowledge base.
4. Enter a question.
5. Select the desired answer language.
6. Inspect the returned answer and source evidence.

Offline mode displays lexical evidence without LLM generation.

Full RAG mode requires neural dependencies, a compatible document index and working Gemini access.

## Git and Generated Files

The following files and directories are excluded from version control:

- node_modules/
- dist/
- Private .env files
- Generated logs and temporary files

The package lock file is retained for reproducible dependency installation.

## Limitations

The frontend depends on backend availability. Citation existence checks do not guarantee semantic support. Retrieval, OCR and generation warnings should be inspected before relying on an answer.

The application is intended for local document question answering rather than public multi-user deployment.

## Related Documentation

- [Project overview](../README.md)
- [Backend documentation](../backend/README.md)
- [Architecture](../docs/ARCHITECTURE.md)
- [Demonstration guide](../docs/ETE_GUIDE.md)