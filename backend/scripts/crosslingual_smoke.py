"""Six live CPU retrieval cases. Each index contains only ONE source language."""
import json
import os
import shutil
import sys
import time
from pathlib import Path
backend = Path(__file__).resolve().parents[1]
os.environ['BHASHASETU_DATA_DIR'] = str(backend/'data/verification/crosslingual')
sys.path.insert(0,str(backend/'src'))
import config
import ingest
from pipeline import retrieve_evidence
queries = {'English':'How many seats does the reading room have?', 'Hindi':'अध्ययन कक्ष में कितनी सीटें हैं?',
           'Hinglish':'Reading room mein kitni seats hain?'}
rows = []
for language in ['English','Hindi']:
    config.PDF_DIR = config.DATA_DIR/language/'pdfs'
    config.PDF_DIR.mkdir(parents=True,exist_ok=True)
    config.BM25_INDEX_PATH = str(config.DATA_DIR/language/'index.json')
    config.CHROMA_DB_DIR = str(config.DATA_DIR/language/'chroma')
    name = f'Synthetic_Library_{language}.pdf'
    shutil.copy2(backend/'samples'/name,config.PDF_DIR/name)
    ingest.ingest_pdfs(config.PDF_DIR,mode='full')
    for query_language, question in queries.items():
        started = time.perf_counter()
        result = retrieve_evidence(question,'C',5,strict=True)
        chunks = result['chunks']
        rows.append({'document_language':language,'query_language':query_language,'question':question,
                     'expected_page':4,'hit_at_1':bool(chunks and chunks[0]['metadata']['page']==4),
                     'hit_at_5':any(c['metadata']['page']==4 for c in chunks),'seconds':time.perf_counter()-started,
                     'chunks':chunks,'scope':'live neural retrieval and reranking; no answer generation'})
out = backend/'verification'; out.mkdir(exist_ok=True)
(out/'crosslingual_smoke.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps([{k:v for k,v in row.items() if k not in ['question','chunks']} for row in rows],indent=2))
