# Requirements traceability

| Origin / requirement | Implementation | Demonstration | Verification |
| --- | --- | --- | --- |
| Course README: participant/project/overview/features | `README.md` | README | Review |
| Course README: technologies/install/usage | `README.md`, `requirements.txt`, `.env.example` | README commands | Clean install |
| Course README: demo/results/future improvements/license | `README.md`, `assets/screenshots`, `results`, `LICENSE` | README | Link review |
| RAG lab: chunking, embeddings, FAISS, retrieval | `src/rag.py` | Notebook retrieval cells | `evaluate.py`, `results/retrieval_results.csv` |
| Chaining lab: `PromptTemplate` | `src/chains.py`, `src/prompts.py` | Notebook | Mocked tests |
| Parser labs: `StructuredOutputParser` | `src/schemas.py` | Notebook | Parser tests |
| PaintMind brief: verified catalog and provenance | `data/products.csv`, `data/source_manifest.csv`, `docs/DATA_SOURCES.md` | Catalog UI | Dataset checks |
| PaintMind brief: synthetic prices labeled | `data/demo_prices.csv`, `docs/DATA_SOURCES.md` | Calculator UI | Dataset checks |
| PaintMind brief: arithmetic, packages, budget | `src/tools.py` | Calculator UI, notebook | `tests/test_tools.py` |
| PaintMind brief: follow-ups and session state | `src/chains.py`, `src/memory.py` | Chat UI | Mocked tests |
| PaintMind brief: English/Arabic | `src/prompts.py` | Notebook, chat | Manual live check when model available |
| PaintMind brief: evaluation and report | `results/`, `docs/EVALUATION.md`, `docs/FINAL_REPORT.md` | Notebook | Recorded commands/results |

An autonomous agent and fine-tuning are conditional items in the brief, not mandatory course README requirements; neither is claimed as implemented.
