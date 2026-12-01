"""CLI entry point using exactly the API retrieval/generation pipeline."""
import argparse
from pipeline import answer_question as run_pipeline
def answer_question(question, use_expansion=True, use_reranker=True, verbose=True, mode=None):
    result = run_pipeline(question, mode=mode, use_expansion=use_expansion, use_reranker=use_reranker)
    if verbose:
        print('Queries:', result['expanded_queries'])
        print('Warnings:', result['warnings'])
    return result['answer']
if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--question', required=True)
    p.add_argument('--no-expansion', action='store_true')
    p.add_argument('--no-rerank', action='store_true')
    p.add_argument('--mode', choices=['offline','full'])
    a = p.parse_args()
    print(answer_question(a.question, not a.no_expansion, not a.no_rerank, mode=a.mode))
