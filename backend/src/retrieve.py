"""Retrieval primitives; heavyweight dependencies load only when requested."""
import config as cfg
from ingest import load_snapshot, simple_tokenize
_embedding_model = None
_reranker_model = None
def _load_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer
        _embedding_model = SentenceTransformer(cfg.EMBEDDING_MODEL_NAME, revision=cfg.EMBEDDING_REVISION, device='cpu')
    return _embedding_model
def _load_reranker_model():
    global _reranker_model
    if _reranker_model is None:
        from sentence_transformers import CrossEncoder
        _reranker_model = CrossEncoder(cfg.RERANKER_MODEL_NAME, revision=cfg.RERANKER_REVISION, device='cpu')
    return _reranker_model
def reload_indexes():
    return load_snapshot()  # No index cache to invalidate.
def dense_search(query, top_k=cfg.TOP_K_DENSE):
    snap = load_snapshot()
    if not snap['entries']:
        return []
    if not snap.get('collection'):
        raise ValueError('Dense index unavailable. Index documents in full mode first.')
    if snap.get('embedding_model') != cfg.EMBEDDING_MODEL_NAME or snap.get('embedding_revision') != cfg.EMBEDDING_REVISION:
        raise ValueError('Embedding configuration changed; rebuild the full index.')
    import chromadb
    collection = chromadb.PersistentClient(path=cfg.CHROMA_DB_DIR).get_collection(snap['collection'])
    vector = _load_embedding_model().encode(query, normalize_embeddings=True).tolist()
    results = collection.query(query_embeddings=[vector], n_results=min(top_k, collection.count()))
    allowed = {e['id'] for e in snap['entries']}
    return [{'id': cid, 'text': text, 'metadata': meta, 'rank': i + 1, 'distance': float(distance)}
            for i, (cid, text, meta, distance) in enumerate(zip(results['ids'][0], results['documents'][0], results['metadatas'][0], results['distances'][0])) if cid in allowed]
def bm25_search(query, top_k=cfg.TOP_K_BM25):
    from rank_bm25 import BM25Okapi
    corpus = load_snapshot()['entries']
    if not corpus or not any(e['tokens'] for e in corpus):
        return []
    tokens = simple_tokenize(query)
    scores = BM25Okapi([e['tokens'] for e in corpus]).get_scores(tokens)
    indices = [i for i, e in enumerate(corpus) if set(tokens).intersection(e['tokens'])]
    indices.sort(key=lambda i: (-float(scores[i]), corpus[i]['id']))
    return [{**corpus[i], 'rank': rank + 1, 'bm25_score': float(scores[i])} for rank, i in enumerate(indices[:top_k])]
def reciprocal_rank_fusion(result_lists, k=cfg.RRF_K, top_k=cfg.TOP_K_FUSED):
    if k < 0 or top_k < 1:
        raise ValueError('Invalid RRF parameters')
    scores, items = {}, {}
    for hits in result_lists:
        seen = set()
        for rank, hit in enumerate(hits, 1):
            cid = hit['id']
            if cid in seen:
                continue
            seen.add(cid)
            scores[cid] = scores.get(cid, 0) + 1 / (k + rank)
            items[cid] = hit
    ids = sorted(scores, key=lambda cid: (-scores[cid], cid))[:top_k]
    return [{**items[cid], 'rank': i + 1, 'rrf_score': scores[cid]} for i, cid in enumerate(ids)]
def rerank(query, candidates, top_k=cfg.TOP_K_RERANKED):
    if not candidates:
        return []
    candidates = candidates[:cfg.MAX_RERANK_CANDIDATES]
    scores = _load_reranker_model().predict([[query, c['text']] for c in candidates])
    pairs = sorted(zip(candidates, scores), key=lambda pair: float(pair[1]), reverse=True)
    return [{**c, 'rank': i + 1, 'rerank_score': float(score)} for i, (c, score) in enumerate(pairs[:top_k])]
def hybrid_retrieve(query, use_reranker=True, top_k=cfg.TOP_K_RERANKED):
    fused = reciprocal_rank_fusion([dense_search(query), bm25_search(query)], top_k=max(cfg.TOP_K_FUSED, top_k))
    return rerank(query, fused, top_k) if use_reranker else fused[:top_k]
