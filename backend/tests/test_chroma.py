"""Actual persistent Chroma, deterministic test vectors (not neural inference)."""
import numpy as np
import config
import ingest
import chromadb
def test_chroma_reindex_reuses_vectors_and_removes_stale(pdf_bytes):
    class Encoder:
        calls = 0
        def encode(self, texts, **kwargs):
            self.calls += len(texts)
            return np.array([[1,0,0] for _ in texts],dtype=np.float32)
    model = Encoder()
    path = config.PDF_DIR/'test.pdf'; path.write_bytes(pdf_bytes(pages=2))
    ingest.ingest_pdfs(config.PDF_DIR,model=model,mode='full')
    first = ingest.load_snapshot(); assert model.calls == 2
    ingest.ingest_pdfs(config.PDF_DIR,model=model,mode='full')
    assert model.calls == 2
    path.write_bytes(pdf_bytes('A changed shorter document.'))
    ingest.ingest_pdfs(config.PDF_DIR,model=model,mode='full')
    snap = ingest.load_snapshot()
    client = chromadb.PersistentClient(path=config.CHROMA_DB_DIR)
    assert client.get_collection(snap['collection']).count() == 1
    assert not set(e['id'] for e in first['entries']).intersection(client.get_collection(snap['collection']).get()['ids'])
    ingest.delete_document(path.name)
    assert client.get_collection(snap['collection']).count() == 0
