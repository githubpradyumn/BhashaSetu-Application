"""Live generation/expansion smoke test on isolated synthetic documents only."""
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
backend = Path(__file__).resolve().parents[1]
os.environ['BHASHASETU_DATA_DIR'] = str(backend/'data/verification/full_smoke')
sys.path.insert(0,str(backend/'src'))
import config
import citations
from ingest import ingest_pdfs
from pipeline import answer_question

queries = {'English':'How many seats does the reading room have?',
           'Hindi':'अध्ययन कक्ष में कितनी सीटें हैं?',
           'Hinglish':'Reading room mein kitni seats hain?'}
record = {'started_utc':datetime.now(timezone.utc).isoformat(),
          'scope':'Synthetic smoke cases, not research accuracy or human review',
          'model':config.GEMINI_MODEL,'transport':config.GEMINI_TRANSPORT,
          'retries':config.GEMINI_RETRIES,'passed':False,'cases':[]}
out = backend/'verification/full_smoke.json'
for language in ['English','Hindi']:
    config.PDF_DIR = config.DATA_DIR/language/'pdfs'
    citations.PDF_DIR = config.PDF_DIR
    config.PDF_DIR.mkdir(parents=True,exist_ok=True)
    config.BM25_INDEX_PATH = str(config.DATA_DIR/language/'index.json')
    config.CHROMA_DB_DIR = str(config.DATA_DIR/language/'chroma')
    name=f'Synthetic_Library_{language}.pdf'
    shutil.copy2(backend/'samples'/name,config.PDF_DIR/name)
    ingest_pdfs(config.PDF_DIR,mode='full')
    cases=list(queries.items())
    if language=='Hindi': cases.append(('English','What is the library director salary?'))
    for query_language,question in cases:
        response=answer_question(question,mode='full',answer_language=query_language)
        row={'document_language':language,'query_language':query_language,'question':question,
             'expected_page':4 if question in queries.values() else None, 'response':response}
        expected_abstention = row['expected_page'] is None
        validation = response['citation_validation']
        row['checks'] = {
            'no_warnings': not response['warnings'],
            'query_expansion': len(response['expanded_queries']) > 1,
            'expected_abstention': response['abstained'] == expected_abstention,
            'valid_citations': expected_abstention or (
                bool(validation['valid']) and not validation['invalid'] and not validation['missing']),
            'expected_source_cited': expected_abstention or any(
                source['cited'] and source['document'] == name and source['page'] == row['expected_page']
                for source in response['sources']),
        }
        row['passed'] = all(row['checks'].values())
        record['cases'].append(row)
        out.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        print(language,query_language,'abstained=',response['abstained'],
              'warnings=',response['warnings'],flush=True)
        if any('Gemini request failed' in warning for warning in response['warnings']):
            print('Stopping live smoke after a provider failure; retained measured evidence.',flush=True)
            sys.exit(1)
record['passed'] = len(record['cases']) == 7 and all(row['passed'] for row in record['cases'])
record['finished_utc'] = datetime.now(timezone.utc).isoformat()
out.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print('Full smoke passed:', record['passed'], flush=True)
sys.exit(0 if record['passed'] else 1)
