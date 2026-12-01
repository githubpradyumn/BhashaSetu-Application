import pytest
import config
import ingest
import retrieve
import pipeline
from query_expansion import parse_variants, expand_query
from citations import validate_citations
def test_unicode_and_chunking():
    assert ingest.simple_tokenize('परीक्षण,हिंदी! English-policy') == ['परीक्षण', 'हिंदी', 'english', 'policy']
    assert ingest.normalize_text('  a\n b\x00 c ') == 'a b c'
    assert ingest.chunk_text('abcdefghij', 4, 1) == ['abcd', 'defg', 'ghij']
    for size, overlap in [(0,0),(3,3),(3,-1)]:
        with pytest.raises(ValueError): ingest.chunk_text('abc', size, overlap)
def test_rrf_global_and_duplicate():
    hits = retrieve.reciprocal_rank_fusion([[{'id':'a'}, {'id':'b'}], [{'id':'b'}, {'id':'b'}]], k=60)
    assert hits[0]['id'] == 'b'
    assert hits[0]['rrf_score'] == pytest.approx(1/62 + 1/61)
    assert len(hits) == 2
def test_expansion_parse_and_failure(monkeypatch):
    assert parse_variants('```json\n["Original", "Hindi", "Hindi", 3, "English"]\n```', 'Original', 1) == ['Original','Hindi']
    with pytest.raises(ValueError): parse_variants('{"q":"x"}', 'q')
    monkeypatch.setattr('query_expansion.generate_text', lambda *a, **k: 'invalid')
    warnings = []
    assert expand_query('q', warnings=warnings) == ['q'] and warnings
    with pytest.raises(RuntimeError): expand_query('q', strict=True)
def test_ingestion_persistence_stale_and_delete(pdf_bytes):
    path = config.PDF_DIR / 'library.pdf'; path.write_bytes(pdf_bytes(pages=2))
    assert ingest.ingest_pdfs(config.PDF_DIR) == 2
    assert retrieve.bm25_search('library')[0]['metadata']['page'] == 1
    assert retrieve.bm25_search('zzzznonexistent') == []
    before = ingest.load_snapshot()
    path.write_bytes(pdf_bytes('New shorter policy.'))
    with pytest.raises(ValueError): ingest.current_corpus()
    ingest.ingest_pdfs(config.PDF_DIR)
    after = ingest.load_snapshot()
    assert len(after['entries']) == 1
    assert not set(e['id'] for e in before['entries']).intersection(e['id'] for e in after['entries'])
    ingest.delete_document(path.name)
    assert not ingest.load_snapshot()['entries'] and not path.exists()
def test_citation_existence(pdf_bytes):
    (config.PDF_DIR / 'x.pdf').write_bytes(pdf_bytes()); ingest.ingest_pdfs(config.PDF_DIR)
    chunks = ingest.load_snapshot()['entries']
    result = validate_citations('Books [S1] fake [S2] malformed [Sx]', chunks)
    assert result['valid'] == ['S1'] and result['invalid'] == ['S2','Sx']
    assert not result['semantic_support_verified']
    assert validate_citations('no references', chunks)['missing']
def test_generation_failure_and_invalid_citation(pdf_bytes, monkeypatch):
    (config.PDF_DIR / 'x.pdf').write_bytes(pdf_bytes()); ingest.ingest_pdfs(config.PDF_DIR)
    monkeypatch.setattr(pipeline, 'dense_search', lambda *a: [])
    monkeypatch.setattr(pipeline, 'generate_answer', lambda *a: 'Made up answer [S99]')
    result = pipeline.answer_question('library', mode='full', use_expansion=False, use_reranker=False)
    assert result['abstained'] and 'withheld' in result['answer']
    def fail(*a): raise RuntimeError('service failure')
    monkeypatch.setattr(pipeline, 'generate_answer', fail)
    result = pipeline.answer_question('library', mode='full', use_expansion=False, use_reranker=False)
    assert result['abstained'] and result['sources'] and result['warnings']
def test_strict_reranker_failure(monkeypatch):
    monkeypatch.setattr(pipeline, 'dense_search', lambda *a: [{'id':'x','text':'t','metadata':{}}])
    monkeypatch.setattr(pipeline, 'bm25_search', lambda *a: [])
    def fail(*a, **k): raise RuntimeError('model missing')
    monkeypatch.setattr(pipeline, 'rerank', fail)
    with pytest.raises(RuntimeError): pipeline.retrieve_evidence('q', 'C', strict=True)
    assert pipeline.retrieve_evidence('q', 'C', strict=False)['warnings']
def test_later_variant_global_fusion(monkeypatch):
    monkeypatch.setattr(pipeline, 'expand_query', lambda *a, **k: ['original','variant'])
    monkeypatch.setattr(pipeline, 'dense_search', lambda q, k: [{'id':'a' if q == 'original' else 'b'}])
    monkeypatch.setattr(pipeline, 'bm25_search', lambda q, k: [] if q == 'original' else [{'id':'b'}])
    assert pipeline.retrieve_evidence('original', 'E', k=1)['chunks'][0]['id'] == 'b'
