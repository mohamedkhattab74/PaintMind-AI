# Evaluation

Measured locally on 2026-12-31 with Python 3.11. The tests and retrieval evaluation are reproducible with commands in the README.

| Check | Sample | Observed result | Meaning |
| --- | ---: | ---: | --- |
| `pytest -q` | 29 tests | 29 passed, 2 deprecation warnings | Arithmetic, comparison, data integrity, session isolation, structured parsing, mocked chain flow |
| `python evaluate.py` | 30 authored product queries | Hit@3 = 30/30 (1.00) | Expected product appears among top three **hybrid retrieval** results |
| Notebook fresh execution | 10 code cells | 10 executed, no cell errors | Live generation cell disabled; recorded live results loaded from file |
| Streamlit agent API and browser | Calculator, catalog, comparison, English and Arabic chat | Completed | Genuine screenshots in `assets/screenshots/` |
| Local Ollama run | 3 interactions | 3 completed | English request, English follow-up, Egyptian Arabic request |

The retrieval evaluator first searches FAISS embeddings, then ranks distinct source records by lexical overlap and exact product name. The 30 labels include 20 English product questions, six Egyptian Arabic name queries, and four comparison/calculation/cost/primer questions. These labels were authored for this small catalog. The result does not estimate performance on unfamiliar products or paraphrases. `results/retrieval_results.csv` contains every query, expected ID, retrieved IDs and hit flag; `results/retrieval_metrics.json` contains the aggregate. Earlier iterations scored 18/30 with raw similarity and 21/30 after Arabic aliases and source deduplication; the final hybrid result is above. Those development iterations were not saved as benchmark claims.

The mocked chain tests inject canned model text to verify parsing, arithmetic, memory, empty recommendations for unknown products, and suppression of invented product claims in final factual fields. They are not real LLM evaluations. The actual local `qwen3:4b-q4_K_M` run is recorded in `results/live_model_results.json`. All three interactions extracted the stated 4 × 5 × 3 m room and 3,000 EGP budget, selected source-backed Wonderwall and Majestic Pure Color, and computed 54 m² with a 4,250 EGP synthetic plan. The follow-up retained dimensions and subtracted 3 m² of openings, producing 51 m² and 3,900 EGP. The Egyptian Arabic request generated an Arabic follow-up question; catalog field labels and deterministic explanatory text remain English. This tiny live set does not establish broad multilingual accuracy. A generated answer must still be reviewed before any real purchase. Two dependency deprecation warnings reflect the course-aligned `langchain_community` FAISS and `LLMChain` APIs.

The 29 test cases cover geometry, openings, invalid/zero/nonfinite values, coverage ranges, package choices, budget status, product comparison, data provenance, parsing failures, reset, mocked follow-ups, and unknown products. The separate 30-query retrieval set covers interior, exterior, names, features, Arabic, comparison, primer, quantities and synthetic cost wording. Unsupported technical questions and adversarial user attempts are not quantitatively measured in a live model; the answer prompt forbids fabrication and the final recommendation cards are built from source records.
