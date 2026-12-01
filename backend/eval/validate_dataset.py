"""Check evidence against actual extracted pages and prevent split leakage."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from ingest import extract_pages, normalize_text

def validate(items, pdf_dir):
    seen, group_splits, doc_splits, errors, cache = set(), {}, {}, [], {}
    for item in items:
        qid = item.get('question_id')
        if not qid or qid in seen:
            errors.append(f'Missing/duplicate question_id: {qid}')
        seen.add(qid)
        for field in ['question','question_group_id','query_language','ground_truth_answer','annotation_status','split']:
            if not item.get(field): errors.append(f'{qid}: missing {field}')
        split = item.get('split', 'development')
        for mapping, key in [(group_splits,item.get('question_group_id')), (doc_splits,item.get('document_group_id',item.get('document_name')))]:
            if key in mapping and mapping[key] != split:
                errors.append(f'{qid}: split leakage for group {key}')
            mapping[key] = split
        if not item.get('answerable', True):
            continue
        name = item.get('document_name')
        path = Path(pdf_dir) / (name or '')
        if not name or Path(name).name != name or not path.is_file():
            errors.append(f'{qid}: missing/unsafe PDF {name}'); continue
        if name not in cache: cache[name] = dict(extract_pages(path))
        pages = item.get('relevant_pages', [])
        if not pages or any(p not in cache[name] for p in pages):
            errors.append(f'{qid}: missing evidence pages'); continue
        text = ' '.join(cache[name][p] for p in pages)
        if not item.get('relevant_passages'):
            errors.append(f'{qid}: missing evidence quotations')
        for passage in item.get('relevant_passages', []):
            if normalize_text(passage) not in text:
                errors.append(f'{qid}: evidence quotation absent from labelled pages')
        for evidence in item.get('relevant_evidence', []):
            other = evidence.get('document')
            other_path = Path(pdf_dir)/(other or '')
            if not other or Path(other).name != other or not other_path.is_file():
                errors.append(f'{qid}: missing/unsafe alternative PDF {other}')
                continue
            if other not in cache:
                cache[other] = dict(extract_pages(other_path))
            if evidence.get('page') not in cache[other]:
                errors.append(f'{qid}: alternative evidence page absent')
    return errors
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('dataset'); p.add_argument('--pdf-dir', required=True)
    a = p.parse_args(); errors = validate(json.loads(Path(a.dataset).read_text(encoding='utf-8')), a.pdf_dir)
    print('\n'.join(errors) if errors else 'Structural, evidence-quotation and split checks passed. Human semantic review still required.')
    sys.exit(bool(errors))
