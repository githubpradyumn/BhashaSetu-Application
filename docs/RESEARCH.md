# BhashaSetu Research Methodology and Findings

## 1. Research Overview

BhashaSetu investigates cross-lingual retrieval-augmented generation for question answering over Indian-language documents.

The research focuses on English, Hindi and Hinglish questions over English and Hindi PDF documents.

The proposed system combines hybrid PDF extraction, multilingual dense retrieval, BM25 lexical retrieval, reciprocal rank fusion, cross-encoder reranking, query expansion and evidence-grounded answer generation.

## 2. Problem Statement

Indian-language document question answering presents several challenges:

- Unreliable embedded text in Hindi PDFs.
- Scanned documents requiring OCR.
- Vocabulary differences between questions and source documents.
- Cross-script and cross-lingual retrieval.
- Code-mixed Hinglish queries.
- Unsupported generated claims.
- Incomplete source evidence.

BhashaSetu addresses these challenges through a modular retrieval and generation pipeline.

## 3. Research Objectives

1. Evaluate the effect of OCR-assisted extraction on document retrieval.
2. Compare lexical and multilingual semantic retrieval.
3. Evaluate reciprocal rank fusion and cross-encoder reranking.
4. Investigate the contribution of multilingual query expansion.
5. Evaluate answer correctness, completeness, faithfulness and citations.
6. Analyze performance across English, Hindi and Hinglish.
7. Examine retrieval quality and computational cost trade-offs.

## 4. Experimental Dataset

| Parameter | Value |
|---|---:|
| English PDFs | 5 |
| Hindi PDFs | 5 |
| Total unique documents | 10 |
| Physical PDF pages | 309 |
| Base questions | 30 |
| Multilingual query variants | 90 |
| Answerable variants | 87 |
| Unanswerable variants | 3 |
| Annotated evidence references | 57 |

The documents cover education policy, information rights, consumer protection, water policy and Indian space missions.

The benchmark contains thirty underlying information needs represented in three languages.

The evidence annotations are non-exhaustive.

## 5. Experimental Methodology

Two isolated document indexes were constructed using the same corpus:

- Native PDF extraction.
- Hybrid native extraction and OCR.

Eight retrieval configurations were evaluated across ninety multilingual queries, producing 720 retrieval records.

Four generation configurations reused frozen retrieval evidence, producing 360 final successful generation responses.

All final responses were evaluated through blinded AI-assisted semantic review.

Statistical analysis accounts for the dependence between language variants of the same underlying question.

## 6. OCR Evaluation

| Metric | Native extraction | Hybrid extraction |
|---|---:|---:|
| Physical pages | 309 | 309 |
| OCR-processed pages | 0 | 158 |
| Nonempty pages | 308 | 308 |
| Indexed chunks | 1393 | 1406 |
| Extraction time | 34.05 s | 1211.88 s |
| Total indexing time | 152.95 s | 1332.49 s |

Hybrid extraction substantially increases preprocessing cost.

Its principal benefit is improving usable text representation for documents with unreliable native text layers.

The evaluation does not establish character-level or word-level OCR accuracy.

## 7. Retrieval Results

| Experiment | Configuration | Hit@5 | Annotated Recall@5 | MRR@5 |
|---|---|---:|---:|---:|
| EXP01 | Native BM25 | 59.77% | 36.44% | 0.4511 |
| EXP02 | Hybrid OCR BM25 | 77.01% | 46.21% | 0.5718 |
| EXP03 | Dense retrieval | 59.77% | 46.74% | 0.4479 |
| EXP04 | Dense + BM25 + RRF | 73.56% | 51.53% | 0.4632 |
| EXP05 | Hybrid retrieval + reranking | 86.21% | 71.46% | 0.7571 |
| EXP06 | Hybrid retrieval + expansion | 78.16% | 57.09% | 0.5330 |
| EXP07 | Full hybrid OCR pipeline | 88.51% | 75.13% | 0.7575 |
| EXP08 | Full native extraction pipeline | 82.76% | 54.79% | 0.6259 |

Retrieval quality metrics are calculated over 87 answerable query variants.

EXP07 achieved the highest observed overall Hit@5, annotated Recall@5 and MRR@5.

## 8. Multilingual Retrieval Performance

| Configuration | English Hit@5 | Hindi Hit@5 | Hinglish Hit@5 |
|---|---:|---:|---:|
| Native BM25 | 79.31% | 20.69% | 79.31% |
| Hybrid OCR BM25 | 79.31% | 72.41% | 79.31% |
| Hybrid retrieval with reranking | 89.66% | 75.86% | 93.10% |
| Full hybrid OCR pipeline | 93.10% | 82.76% | 89.66% |

Hybrid OCR increased Hindi BM25 Hit@5 by 51.72 percentage points.

The full pipeline achieved the highest observed English and Hindi Hit@5.

The reranked configuration without query expansion achieved the highest observed Hinglish Hit@5.

These results indicate that query expansion does not consistently improve every language.

## 9. Generation Results

| Configuration | Correctness | Completeness | Faithfulness | Citation correctness |
|---|---:|---:|---:|---:|
| GEN01 | 76.44% | 70.69% | 98.53% | 98.53% |
| GEN02 | 72.41% | 67.24% | 99.25% | 99.25% |
| GEN03 | 86.78% | 82.18% | 99.38% | 97.50% |
| GEN04 | 85.06% | 80.46% | 98.15% | 96.30% |

Generation configurations correspond to:

- GEN01: Hybrid OCR BM25.
- GEN02: Dense and sparse retrieval with RRF.
- GEN03: Hybrid retrieval with reranking.
- GEN04: Full hybrid OCR retrieval pipeline.

Correctness and completeness are normalized semantic review scores rather than exact-match accuracy.

Faithfulness evaluates substantive answers against retrieved evidence.

GEN03 achieved the highest observed correctness and completeness.

GEN04 achieved the lowest false abstention rate.

## 10. Abstention Analysis

| Configuration | False abstention rate | Correct rejection rate |
|---|---:|---:|
| GEN01 | 21.84% | 100% |
| GEN02 | 22.99% | 100% |
| GEN03 | 8.05% | 100% |
| GEN04 | 6.90% | 100% |

The correct rejection results are based on three language variants of one unanswerable base question per configuration.

They do not establish general abstention reliability.

Provider failures were handled separately from semantic abstentions.

## 11. Retrieval Efficiency

| Experiment | Mean retrieval latency |
|---|---:|
| EXP01 | 0.2039 s |
| EXP02 | 0.2020 s |
| EXP03 | 0.0994 s |
| EXP04 | 0.2226 s |
| EXP05 | 1.5894 s |
| EXP06 | 1.2742 s |
| EXP07 | 3.3251 s |
| EXP08 | 3.6779 s |

The full retrieval pipeline improves observed evidence coverage at increased computational cost.

The retrieval timing excludes model initialization, warm-up and live query expansion generation.

The measurements represent the local experimental environment rather than production service guarantees.

## 12. Statistical Analysis

The analysis uses:

- 10,000 bootstrap resamples.
- 95% percentile confidence intervals.
- 10,000 paired sign-flip permutation iterations.
- Clustering by 29 answerable base questions.
- Holm correction across 27 comparisons.
- Random seed 42.

Nine retrieval comparisons remained statistically significant after Holm correction.

The supported improvements concern selected OCR and reranking comparisons.

No generation comparison or query expansion improvement remained statistically significant after multiple-comparison correction.

The statistical analysis is exploratory.

## 13. Experimental Integrity

The evaluation preserves:

- Original document corpus.
- Benchmark and ground truth.
- Native and hybrid indexes.
- Verified query expansion cache.
- Retrieval evaluation reports.
- Original generation responses.
- Provider recovery records.
- Semantic review records.
- Statistical analysis outputs.

A SHA256 freeze manifest protects 154 experimental input files.

The latest recorded integrity verification reported zero missing and zero modified files.

The manifest does not comprehensively protect physical vector database files or exact model weight revisions.

## 14. Principal Research Contributions

The project contributes:

1. A modular English, Hindi and Hinglish document question-answering system.
2. Hybrid PDF extraction with Hindi OCR support.
3. Controlled comparisons of native and OCR-assisted retrieval.
4. Retrieval ablations covering dense search, BM25, fusion, reranking and expansion.
5. A multilingual benchmark with annotated document-page evidence.
6. A generation evaluation using frozen retrieval evidence.
7. Failure-aware provider recovery and response provenance.
8. Cluster-aware statistical analysis of multilingual query variants.

These contributions describe the implemented system and evaluated methodology without claiming novelty over all existing RAG systems.

## 15. Limitations

The evaluation uses a small corpus and thirty underlying questions.

Ground truth annotations are non-exhaustive.

OCR can introduce numerical and textual errors.

The semantic review is AI-assisted rather than independently human-validated.

Only one underlying unanswerable question is evaluated.

Complete multi-document evidence retrieval was not achieved for the mandatory multi-document question variants.

Generation recovery introduces temporal and provider-related confounding.

The verified expansion cache contains both model-generated and assistant-authored reformulations.

Exact model revisions were not fully established.

The experiments do not establish production scalability or generalization to all Indian languages.

## 16. Future Work

Potential extensions include:

- Larger multilingual document collections.
- Additional Indian languages.
- Independent human semantic evaluation.
- OCR accuracy benchmarking.
- Improved numerical extraction.
- Multi-document retrieval and reasoning.
- More extensive unanswerable-question testing.
- Alternative multilingual embedding models.
- Controlled end-to-end latency evaluation.
- Production authentication and deployment security.

## 17. Conclusion

BhashaSetu demonstrates a functional approach to multilingual document retrieval and grounded question answering.

The measured results support the usefulness of OCR-assisted extraction and cross-encoder reranking within the evaluated corpus.

The full retrieval configuration achieved 88.51% Hit@5 and 75.13% annotated Recall@5.

The highest observed generation correctness score was 86.78%, achieved by the reranked configuration without query expansion.

The findings also demonstrate that additional retrieval components do not necessarily improve every downstream generation metric.

Further evaluation is required before generalizing these results beyond the current benchmark.

## 18. Related Research Artifacts

- `evaluation/README.md`: detailed experimental protocol.
- `evaluation/dataset/`: benchmark and ground truth.
- `evaluation/results/retrieval/`: retrieval evaluation reports.
- `evaluation/results/statistics/`: statistical analysis.
- `evaluation/results/semantic_review/`: semantic review records.
- `research/SOURCES.md`: document and research source references.
- `research/references.bib`: bibliography.

Research artifacts should be preserved alongside the manuscript to support verification and reproducibility.