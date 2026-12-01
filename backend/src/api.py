"""Local single-worker API. React production bundle is served on the same origin."""
import io
import os
import re
import uuid
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import config as cfg
import ingest
import retrieve
from pipeline import answer_question
cfg.PDF_DIR.mkdir(parents=True, exist_ok=True)
app = FastAPI(title='BhashaSetu API', version='2.0')
app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:5173', 'http://127.0.0.1:5173'],
                   allow_methods=['GET', 'POST', 'DELETE'], allow_headers=['Content-Type'])
class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    use_expansion: bool = True
    use_reranker: bool = True
    answer_language: Literal['auto','English','Hindi','Hinglish'] = 'auto'
    mode: Literal['offline','full'] | None = None
def safe_name(name):
    if not name or len(name) > 180 or name != Path(name).name or any(c in name for c in '/\\:<>|?*"') or any(ord(c) < 32 for c in name):
        raise HTTPException(400, 'Unsafe PDF filename.')
    if not name.lower().endswith('.pdf') or name.startswith('.') or name.rstrip(' .') != name:
        raise HTTPException(400, 'Choose a filename ending in .pdf.')
    if re.match(r'^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)', name, re.I):
        raise HTTPException(400, 'Reserved filename.')
    return name
@app.get('/api/health')
def health():
    snap = ingest.load_snapshot()
    return {'status':'ok', 'mode':cfg.MODE, 'gemini_configured':bool(cfg.GEMINI_API_KEY),
            'dense_index_ready':bool(snap.get('collection')),
            'embedding_loaded':retrieve._embedding_model is not None, 'reranker_loaded':retrieve._reranker_model is not None,
            'indexed_documents':len(snap['documents']), 'chunks':len(snap['entries']), 'config':cfg.public_config()}
@app.get('/api/documents')
def documents():
    snap = ingest.load_snapshot()
    paths = sorted(p for p in cfg.PDF_DIR.iterdir() if p.suffix.lower() == '.pdf')
    return {'documents':[p.name for p in paths], 'details':[{'name':p.name,
            'indexed':snap['documents'].get(p.name, {}).get('sha256') == ingest.file_hash(p),
            'size_bytes':p.stat().st_size} for p in paths]}
@app.post('/api/upload')
def upload(files: list[UploadFile] = File(...)):
    if not 1 <= len(files) <= 10:
        raise HTTPException(400, 'Upload 1 to 10 PDFs per request.')
    staged, duplicates = [], []
    with ingest.INDEX_LOCK:
        hashes = {ingest.file_hash(p):p.name for p in cfg.PDF_DIR.iterdir() if p.suffix.lower() == '.pdf'}
        names = set()
        try:
            for file in files:
                name = safe_name(file.filename)
                if name.casefold() in names:
                    raise HTTPException(400, 'Duplicate filenames in batch.')
                names.add(name.casefold())
                payload = file.file.read(cfg.MAX_UPLOAD_BYTES + 1)
                if len(payload) > cfg.MAX_UPLOAD_BYTES:
                    raise HTTPException(413, 'PDF exceeds upload size limit.')
                if not payload.startswith(b'%PDF-'):
                    raise HTTPException(400, 'File is not a PDF.')
                try:
                    ingest.extract_pages(io.BytesIO(payload))
                except ValueError as exc:
                    raise HTTPException(400, str(exc)) from None
                digest = ingest.hashlib.sha256(payload).hexdigest()
                if digest in hashes:
                    duplicates.append(hashes[digest])
                    continue
                if (cfg.PDF_DIR / name).exists():
                    raise HTTPException(409, 'Filename already exists with different content. Delete it or rename the upload.')
                hashes[digest] = name
                staged.append((name, payload))
            for name, payload in staged:
                temp = cfg.PDF_DIR / f'.{uuid.uuid4().hex}.tmp'
                try:
                    temp.write_bytes(payload)
                    os.replace(temp, cfg.PDF_DIR / name)
                finally:
                    temp.unlink(missing_ok=True)
        finally:
            for file in files:
                file.file.close()
    return {'status':'uploaded', 'files':[name for name, _ in staged], 'duplicates':duplicates}
@app.post('/api/index')
def index(reset: bool = False, mode: Literal['offline','full'] | None = None):
    try:
        count = ingest.ingest_pdfs(cfg.PDF_DIR, reset=reset, mode=mode)
        snap = ingest.load_snapshot()
        return {'status':'indexed', 'files_indexed':len(snap['documents']), 'chunks_indexed':count,
                'mode':snap['mode'], 'indexing_seconds':snap['indexing_seconds'], 'embedding_seconds':snap['embedding_seconds']}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from None
    except Exception:
        raise HTTPException(503, 'Indexing failed. Check model installation/network; previous index remains active.') from None
@app.delete('/api/documents/{name}')
def delete(name: str):
    safe_name(name)
    if not (cfg.PDF_DIR / name).is_file():
        raise HTTPException(404, 'Document not found.')
    try:
        ingest.delete_document(name)
    except Exception:
        raise HTTPException(503, 'Deletion could not finish; refresh documents and reindex to synchronize.') from None
    return {'status':'deleted', 'document':name}
@app.get('/api/documents/{name}')
def download(name: str):
    safe_name(name)
    if not (cfg.PDF_DIR / name).is_file():
        raise HTTPException(404, 'Document not found.')
    return FileResponse(cfg.PDF_DIR / name, media_type='application/pdf', filename=name)
@app.post('/api/query')
def query(req: QueryRequest):
    if not req.question.strip():
        raise HTTPException(400, 'Question cannot be empty.')
    try:
        result = answer_question(req.question, mode=req.mode, use_expansion=req.use_expansion,
                                 use_reranker=req.use_reranker, answer_language=req.answer_language)
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    except Exception:
        raise HTTPException(503, 'Retrieval unavailable. Check models and index, or select offline mode.') from None
    return result
@app.get('/demo')
def demo():
    return FileResponse(Path(__file__).with_name('demo.html'))
dist = Path(cfg.BASE_DIR).parent / 'frontend' / 'dist'
if dist.is_dir():
    app.mount('/', StaticFiles(directory=str(dist), html=True), name='frontend')
else:
    @app.get('/')
    def root():
        return {'message':'Build the React frontend, or open /demo for the backup interface.', 'docs':'/docs'}
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=int(os.getenv('PORT', '8000')))
