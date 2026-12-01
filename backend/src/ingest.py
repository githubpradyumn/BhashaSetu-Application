
"""Page-aware ingestion with hybrid PDF extraction,
atomic snapshots and incremental embedding reuse."""

import argparse
import hashlib
import json
import os
import threading
import time
import unicodedata
import uuid
from pathlib import Path

import config as cfg
from pdf_extractor import extract_pdf_pages

INDEX_LOCK = threading.RLock()


def normalize_text(text):

    text = "".join(
        "\ufffd" if "\ud800" <= c <= "\udfff" else c
        for c in text
    )

    return ' '.join(
        unicodedata.normalize('NFC', text)
        .replace(chr(0), ' ')
        .split()
    )

def simple_tokenize(text):
    text = unicodedata.normalize('NFC', text).casefold()

    return ''.join(
        c if unicodedata.category(c)[0] in 'LNM' else ' '
        for c in text
    ).split()



def extract_pages(pdf_path):

    try:

        records = extract_pdf_pages(pdf_path)

        pages = [
            (record["page"], record["text"])
            for record in records
            if record["text"]
        ]

        if not pages:
            raise ValueError(
                "No extractable text. Empty or scanned PDF."
            )

        return pages

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError(
            "Cannot parse PDF; it may be corrupted."
        ) from exc

def chunk_text(
    text,
    chunk_size=cfg.CHUNK_SIZE,
    overlap=cfg.CHUNK_OVERLAP
):
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError('Require chunk_size > overlap >= 0')

    chunks, start = [], 0

    while start < len(text):

        end = min(start + chunk_size, len(text))

        if end < len(text):
            boundary = text.rfind(
                ' ',
                start + chunk_size // 2,
                end
            )

            if boundary > start:
                end = boundary

        if text[start:end].strip():
            chunks.append(text[start:end].strip())

        if end == len(text):
            break

        start = max(start + 1, end - overlap)

    return chunks


def file_hash(path):
    with open(path, 'rb') as handle:
        return hashlib.file_digest(
            handle, 'sha256'
        ).hexdigest()


def load_snapshot():
    path = Path(cfg.BM25_INDEX_PATH)

    if path.exists():
        return json.loads(
            path.read_text(encoding='utf-8')
        )

    return {
        'entries': [],
        'documents': {},
        'collection': None
    }


def save_snapshot(snapshot):
    path = Path(cfg.BM25_INDEX_PATH)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp = path.with_suffix('.tmp')

    temp.write_text(
        json.dumps(snapshot, ensure_ascii=False),
        encoding='utf-8'
    )

    os.replace(temp, path)


def current_corpus():
    snap = load_snapshot()

    actual = {
        p.name: file_hash(p)
        for p in cfg.PDF_DIR.glob('*')
        if p.is_file() and p.suffix.lower() == '.pdf'
    }

    indexed = {
        name: meta['sha256']
        for name, meta in snap['documents'].items()
    }

    if actual != indexed:
        raise ValueError(
            'Documents changed. Index the collection '
            'before asking questions.'
        )

    return snap


def ingest_pdfs(
    pdf_dir,
    reset=False,
    model=None,
    batch_size=cfg.EMBEDDING_BATCH_SIZE,
    mode=None
):
    mode = mode or cfg.MODE

    if mode not in ('offline', 'full'):
        raise ValueError('Unknown indexing mode')

    if batch_size < 1:
        raise ValueError('Batch size must be positive')

    started = time.perf_counter()

    with INDEX_LOCK:

        old = load_snapshot()

        documents, entries = {}, []

        extraction_started = time.perf_counter()

        for path in sorted(Path(pdf_dir).iterdir()):

            if not path.is_file():
                continue

            if path.suffix.lower() != '.pdf':
                continue

            digest = file_hash(path)

            doc_id = hashlib.sha256(
                path.name.casefold().encode()
            ).hexdigest()[:16]

            records = extract_pdf_pages(path)

            if not any(r["text"] for r in records):
                raise ValueError(
                    f"No usable text extracted: {path.name}"
                )

            documents[path.name] = {
                'document_id': doc_id,
                'sha256': digest,
                'pages': len(records),

                'extraction_mode':
                    cfg.PDF_EXTRACTION_MODE,

                'native_pages': sum(
                    r["extraction_method"] == "native"
                    for r in records
                ),

                'ocr_pages': sum(
                    r["extraction_method"] == "ocr"
                    for r in records
                ),

                'empty_pages': sum(
                    not r["text"]
                    for r in records
                ),

                'review_pages': sum(
                    r["requires_review"]
                    for r in records
                ),

                'ocr_errors': sum(
                    r["ocr_error"]
                    for r in records
                ),

                'page_extraction': [
                    {
                        k: v
                        for k, v in r.items()
                        if k != "text"
                    }
                    for r in records
                ]
            }

            for record in records:

                page = record["page"]

                text = normalize_text(
                    record["text"]
                )

                if not text:
                    continue

                language = (
                    'Devanagari (language unverified)'
                    if any(
                        '\u0900' <= c <= '\u097f'
                        for c in text
                    )
                    else 'unknown'
                )

                for i, chunk in enumerate(chunk_text(text)):

                    text_hash = hashlib.sha256(
                        chunk.encode('utf-8')
                    ).hexdigest()[:16]

                    cid = (
                        f'{doc_id}_{digest[:12]}'
                        f'_p{page}_c{i}_{text_hash}'
                    )

                    entries.append({
                        'id': cid,
                        'text': chunk,
                        'tokens': simple_tokenize(chunk),

                        'metadata': {
                            'document_id': doc_id,
                            'source': path.name,
                            'page': page,
                            'chunk_index': i,
                            'chunk_id': cid,
                            'document_language': language,
                            'sha256': digest,

                            'extraction_method':
                                record["extraction_method"],

                            'ocr_confidence':
                                record["ocr_confidence"],

                            'requires_review':
                                record["requires_review"],

                            'numeric_discrepancy':
                                record["numeric_discrepancy"],

                            'ocr_error':
                                record["ocr_error"]
                        }
                    })

        extraction_seconds = (
            time.perf_counter() - extraction_started
        )

        collection_name = None
        client = None
        embedding_seconds = 0.0

        reused_embeddings = 0
        generated_embeddings = 0

        if mode == 'full' and entries:

            import chromadb
            from retrieve import _load_embedding_model

            model = model or _load_embedding_model()

            client = chromadb.PersistentClient(
                path=cfg.CHROMA_DB_DIR
            )

            collection_name = (
                f'bhashasetu_{uuid.uuid4().hex}'
            )

            collection = client.create_collection(
                collection_name,
                metadata={'hnsw:space': 'cosine'}
            )

            previous = None

            try:

                if (
                    not reset
                    and old.get('collection')
                    and old.get('embedding_model')
                        == cfg.EMBEDDING_MODEL_NAME
                    and old.get('embedding_revision')
                        == cfg.EMBEDDING_REVISION
                ):
                    previous = client.get_collection(
                        old['collection']
                    )

                for offset in range(
                    0, len(entries), batch_size
                ):

                    batch = entries[
                        offset:offset + batch_size
                    ]

                    reused = {}

                    if previous is not None:

                        cached = previous.get(
                            ids=[e['id'] for e in batch],
                            include=['embeddings']
                        )

                        if cached['embeddings'] is not None:
                            reused = dict(zip(
                                cached['ids'],
                                cached['embeddings']
                            ))

                    reused_embeddings += len(reused)

                    missing = [
                        e for e in batch
                        if e['id'] not in reused
                    ]

                    tick = time.perf_counter()

                    if missing:

                        vectors = model.encode(
                            [e['text'] for e in missing],
                            normalize_embeddings=True,
                            batch_size=batch_size
                        )

                        reused.update(zip(
                            [e['id'] for e in missing],
                            vectors
                        ))

                        generated_embeddings += len(missing)

                    embedding_seconds += (
                        time.perf_counter() - tick
                    )

                    collection.upsert(
                        ids=[
                            e['id'] for e in batch
                        ],

                        documents=[
                            e['text'] for e in batch
                        ],

                        metadatas=[
                            e['metadata'] for e in batch
                        ],

                        embeddings=[
                            [
                                float(v)
                                for v in reused[e['id']]
                            ]
                            for e in batch
                        ]
                    )

            except Exception:

                client.delete_collection(collection_name)

                raise

        snapshot = {
            'entries': entries,
            'documents': documents,
            'collection': collection_name,

            'mode': mode,

            'embedding_model':
                cfg.EMBEDDING_MODEL_NAME,

            'embedding_revision':
                cfg.EMBEDDING_REVISION,

            'chunk_size':
                cfg.CHUNK_SIZE,

            'chunk_overlap':
                cfg.CHUNK_OVERLAP,

            'extraction_mode':
                cfg.PDF_EXTRACTION_MODE,

            'ocr_dpi':
                cfg.OCR_DPI,

            'ocr_psm':
                cfg.OCR_PSM,

            'ocr_min_confidence':
                cfg.OCR_MIN_CONFIDENCE,

            'ocr_min_characters':
                cfg.OCR_MIN_CHARACTERS,

            'total_documents':
                len(documents),

            'total_pages': sum(
                d['pages']
                for d in documents.values()
            ),

            'total_chunks':
                len(entries),

            'total_native_pages': sum(
                d['native_pages']
                for d in documents.values()
            ),

            'total_ocr_pages': sum(
                d['ocr_pages']
                for d in documents.values()
            ),

            'total_empty_pages': sum(
                d['empty_pages']
                for d in documents.values()
            ),

            'total_review_pages': sum(
                d['review_pages']
                for d in documents.values()
            ),

            'total_ocr_errors': sum(
                d['ocr_errors']
                for d in documents.values()
            ),

            'reused_embeddings':
                reused_embeddings,

            'generated_embeddings':
                generated_embeddings,

            'extraction_seconds':
                round(extraction_seconds, 4),

            'embedding_seconds':
                round(embedding_seconds, 4),

            'indexing_seconds':
                round(time.perf_counter() - started, 4)
        }

        try:
            save_snapshot(snapshot)

        except Exception:

            if client and collection_name:
                try:
                    client.delete_collection(collection_name)
                except Exception:
                    pass

            raise

        if client and old.get('collection'):

            try:
                client.delete_collection(
                    old['collection']
                )

            except Exception:
                pass

        return len(entries)


def delete_document(name):

    with INDEX_LOCK:

        snap = load_snapshot()

        snap['entries'] = [
            e for e in snap['entries']
            if e['metadata']['source'] != name
        ]

        snap['documents'].pop(name, None)

        snap['total_documents'] = len(
            snap['documents']
        )

        snap['total_chunks'] = len(
            snap['entries']
        )

        for key in (
            'pages',
            'native_pages',
            'ocr_pages',
            'empty_pages',
            'review_pages',
            'ocr_errors'
        ):
            snap[f'total_{key}'] = sum(
                d.get(key, 0)
                for d in snap['documents'].values()
            )

        save_snapshot(snap)

        (cfg.PDF_DIR / name).unlink()

        if snap.get('collection'):

            import chromadb

            chromadb.PersistentClient(
                path=cfg.CHROMA_DB_DIR
            ).get_collection(
                snap['collection']
            ).delete(
                where={'source': name}
            )


if __name__ == '__main__':

    parser = argparse.ArgumentParser()

    parser.add_argument(
        '--pdf_dir',
        default=str(cfg.PDF_DIR)
    )

    parser.add_argument(
        '--reset',
        action='store_true'
    )

    parser.add_argument(
        '--mode',
        choices=['offline', 'full'],
        default=cfg.MODE
    )

    args = parser.parse_args()

    count = ingest_pdfs(
        args.pdf_dir,
        reset=args.reset,
        mode=args.mode
    )

    snapshot = load_snapshot()

    print("\n" + "=" * 60)
    print("BHASHASETU INGESTION SUMMARY")
    print("=" * 60)

    print("Indexing mode:", snapshot['mode'])
    print("Extraction mode:", snapshot['extraction_mode'])
    print("Documents:", snapshot['total_documents'])
    print("Physical pages:", snapshot['total_pages'])
    print("Native pages:", snapshot['total_native_pages'])
    print("OCR pages:", snapshot['total_ocr_pages'])
    print("Empty pages:", snapshot['total_empty_pages'])
    print("Review pages:", snapshot['total_review_pages'])
    print("OCR errors:", snapshot['total_ocr_errors'])
    print("Total chunks:", count)
    print("Reused embeddings:", snapshot['reused_embeddings'])
    print("Generated embeddings:", snapshot['generated_embeddings'])
    print("Extraction time:", snapshot['extraction_seconds'], "s")
    print("Embedding time:", snapshot['embedding_seconds'], "s")
    print("Total indexing time:", snapshot['indexing_seconds'], "s")

    print("=" * 60)
