import pytest
from metrics import retrieval_metrics
from validate_dataset import validate
def chunk(doc, page): return {'metadata':{'source':doc,'page':page}}
def test_page_metrics_deduplicate_and_cutoff():
    result = retrieval_metrics([chunk('x',1),chunk('x',1),chunk('y',2),chunk('x',3)], {('y',2),('x',3)})
    assert result['hit@1'] == 0
    assert result['mrr@5'] == .5
    assert result['precision@3'] == pytest.approx(2/3)
    assert result['recall@3'] == 1
    assert 0 < result['ndcg@3'] < 1
    assert result['precision@10'] == .2
def test_no_relevance_not_recall_zero():
    assert retrieval_metrics([], set())['recall@5'] is None
def test_split_leakage():
    rows = [{'question_id':str(i), 'question':'q', 'question_group_id':'same', 'document_group_id':'same-doc',
             'query_language':'English','ground_truth_answer':'a','annotation_status':'candidate',
             'split':split,'answerable':False} for i, split in enumerate(['development','test'])]
    assert any('leakage' in e for e in validate(rows, '.'))

def test_alternative_evidence_must_exist(tmp_path,monkeypatch):
    import validate_dataset
    (tmp_path/'main.pdf').write_bytes(b'test stub')
    monkeypatch.setattr(validate_dataset,'extract_pages',lambda _: [(1,'support')])
    row={'question_id':'q','question':'q','question_group_id':'g','document_group_id':'d',
         'query_language':'English','ground_truth_answer':'a','annotation_status':'candidate',
         'split':'development','document_name':'main.pdf','relevant_pages':[1],
         'relevant_passages':['support'],'relevant_evidence':[{'document':'missing.pdf','page':1}]}
    assert any('alternative PDF' in e for e in validate([row],tmp_path))
