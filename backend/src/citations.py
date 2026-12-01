"""Validate citation identifiers and existence, never semantic entailment."""
import re
from ingest import load_snapshot
from config import PDF_DIR

def validate_citations(answer, chunks):
    identifiers = re.findall(r'\[S([^\]]*)\]', answer)
    snapshot = load_snapshot()
    valid, invalid = [], []
    for identifier in dict.fromkeys(identifiers):
        if not identifier.isdigit() or not 1 <= int(identifier) <= len(chunks):
            invalid.append('S' + identifier)
            continue
        chunk = chunks[int(identifier) - 1]
        meta = chunk['metadata']
        doc = snapshot['documents'].get(meta['source'])
        if not doc or not (PDF_DIR / meta['source']).is_file() or not 1 <= meta['page'] <= doc['pages']:
            invalid.append('S' + identifier)
        else:
            valid.append('S' + identifier)
    return {'valid': valid, 'invalid': invalid, 'missing': not identifiers,
            'semantic_support_verified': False, 'scope': 'retrieved identifier, document and page existence'}
