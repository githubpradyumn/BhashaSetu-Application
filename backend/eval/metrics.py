"""Binary page-level relevance; deduplicate pages before assigning ranks."""
import math

def ranked_pages(chunks):
    return list(dict.fromkeys((c['metadata']['source'], int(c['metadata']['page'])) for c in chunks))

def relevant_pages(item):
    if 'relevant_evidence' in item:
        return {(e['document'], int(e['page'])) for e in item['relevant_evidence']}
    if 'expected_source' in item:
        return {(item['expected_source'], int(item['expected_page']))}
    return {(item['document_name'], int(p)) for p in item.get('relevant_pages', [])}

def retrieval_metrics(chunks, relevant, cutoffs=(1,3,5,10)):
    pages = ranked_pages(chunks)
    result = {}
    for k in cutoffs:
        flags = [page in relevant for page in pages[:k]]
        hits = sum(flags)
        result[f'hit@{k}'] = float(hits > 0)
        result[f'precision@{k}'] = hits / k
        result[f'recall@{k}'] = hits / len(relevant) if relevant else None
        result[f'mrr@{k}'] = next((1/(i+1) for i, yes in enumerate(flags) if yes), 0.0)
        dcg = sum(1/math.log2(i+2) for i, yes in enumerate(flags) if yes)
        ideal = sum(1/math.log2(i+2) for i in range(min(k,len(relevant))))
        result[f'ndcg@{k}'] = dcg/ideal if ideal else None
    return result

def normalized_exact_match(answer, truth):
    from ingest import simple_tokenize
    return float(simple_tokenize(answer) == simple_tokenize(truth))

def token_f1(answer, truth):
    from collections import Counter
    from ingest import simple_tokenize
    a, b = Counter(simple_tokenize(answer)), Counter(simple_tokenize(truth))
    overlap = sum((a & b).values())
    return 2*overlap/(sum(a.values())+sum(b.values())) if a or b else 1.0
