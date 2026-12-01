"""Shared API/CLI/evaluation pipeline; full research runs never silently fall back."""
import time
import config as cfg
from ingest import INDEX_LOCK, current_corpus, normalize_text
from retrieve import dense_search, bm25_search, reciprocal_rank_fusion, rerank
from query_expansion import expand_query
from llm import generate_answer
from citations import validate_citations

CONFIGS = {'S': (False, True, False, False), 'A': (True, False, False, False),
           'B': (True, True, False, False), 'C': (True, True, True, False),
           'D': (True, True, True, True), 'E': (True, True, False, True)}

def retrieve_evidence(question, config='D', k=cfg.TOP_K_RERANKED, strict=True):
    if config not in CONFIGS:
        raise ValueError('Unknown retrieval configuration')
    dense, sparse, reranking, expansion = CONFIGS[config]
    warnings, timings = [], {}
    start = time.perf_counter()
    variants = expand_query(question, strict=strict, warnings=warnings) if expansion else [question]
    timings['expansion_seconds'] = time.perf_counter() - start
    ranked_lists, trace = [], []
    start = time.perf_counter()
    for variant in variants:
        d = dense_search(variant, max(k, cfg.TOP_K_DENSE)) if dense else []
        s = bm25_search(variant, max(k, cfg.TOP_K_BM25)) if sparse else []
        ranked_lists.extend([hits for hits in (d, s) if hits])
        trace.append({'query': variant, 'dense': d, 'bm25': s})
    timings['retrieval_seconds'] = time.perf_counter() - start
    # Fuse ALL original/expanded ranked lists before any candidate truncation.
    fused = reciprocal_rank_fusion(ranked_lists, top_k=max(k, cfg.TOP_K_FUSED))
    start = time.perf_counter()
    if reranking:
        try:
            hits = rerank(question, fused, top_k=k)
        except Exception:
            if strict:
                raise
            warnings.append('Reranker unavailable; displaying global fused ranking.')
            hits = fused[:k]
    else:
        hits = fused[:k]
    timings['reranking_seconds'] = time.perf_counter() - start
    return {'chunks': hits, 'expanded_queries': variants, 'trace': trace, 'fused': fused,
            'warnings': warnings, 'timings': timings, 'configuration': config}

def answer_question(question, mode=None, use_expansion=True, use_reranker=True, answer_language='auto'):
    mode = mode or cfg.MODE
    question = normalize_text(question)
    start = time.perf_counter()
    with INDEX_LOCK:
        snap = current_corpus()
        if not snap['entries']:
            raise FileNotFoundError('Upload and index PDF documents first.')
        configuration = 'S' if mode == 'offline' else ('D' if use_expansion and use_reranker else 'E' if use_expansion else 'C' if use_reranker else 'B')
        result = retrieve_evidence(question, config=configuration, strict=False)
        chunks = result.pop('chunks')
        abstained = not chunks
        generation_started = time.perf_counter()
        if not chunks:
            answer = 'No supporting evidence was found in the indexed documents.'
        elif mode == 'offline':
            answer = 'Offline lexical evidence retrieval — these are matching passages, not a generated answer.\n\n' + '\n\n'.join(f"[S{i}] {c['text']}" for i, c in enumerate(chunks, 1))
        else:
            try:
                answer = generate_answer(question, chunks, answer_language)
                if not answer.strip():
                    raise RuntimeError('Empty model response')
            except Exception:
                answer = 'Answer generation is unavailable. Inspect the retrieved passages below or use offline mode.'
                result['warnings'].append('Gemini request failed; no generated answer is being presented.')
                abstained = True
            if answer.strip() == 'INSUFFICIENT_EVIDENCE':
                answer = {'Hindi': 'दस्तावेज़ों में इस प्रश्न का उत्तर देने के लिए पर्याप्त जानकारी नहीं है.',
                          'Hinglish': 'Documents mein is sawaal ka jawab dene ke liye kaafi jaankari nahi hai.'}.get(answer_language, 'The documents do not contain enough evidence to answer this question.')
                abstained = True
        validation = validate_citations(answer, chunks)
        if mode == 'full' and not abstained and (validation['invalid'] or validation['missing']):
            answer = 'The generated answer failed citation validation and was withheld. Please inspect the evidence or rephrase the question.'
            result['warnings'].append('Missing or invalid citations detected. Existence checks do not establish semantic support.')
            abstained = True
        sources = [{'document': c['metadata']['source'], 'page': c['metadata']['page'], 'text': c['text'],
                    'chunk_id': c['id'], 'citation_id': f'S{i}', 'cited': not abstained and f'S{i}' in validation['valid']}
                   for i, c in enumerate(chunks, 1)]
        result['timings']['generation_seconds'] = time.perf_counter() - generation_started
        result['timings']['total_seconds'] = time.perf_counter() - start
        return {'answer': answer, 'sources': sources, 'mode': mode,
                'abstained': abstained, 'citation_validation': validation, 'original_query': question,
                'active_models': {'embedding': cfg.EMBEDDING_MODEL_NAME if mode == 'full' else None,
                                  'reranker': cfg.RERANKER_MODEL_NAME if mode == 'full' and use_reranker else None,
                                  'generation': cfg.GEMINI_MODEL if mode == 'full' else None}, **result}
