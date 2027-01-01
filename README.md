# PaintMind AI

**Intelligent Paint Store Assistant & Sales Advisor**
**Author:** Mohamed Ahmed Khattab · Tips Hindawi LLM Program graduation project

## Challenge submission

| Field | Value |
| --- | --- |
| Full name | Mohamed Ahmed Khattab |
| Project | PaintMind AI |
| GitHub username | [mohamedkhattab74](https://github.com/mohamedkhattab74) |
| Challenge batch | June–July 2026 |
| Training program | Large Language Models (LLMs) Program |
| Organization | [Edrak for Ai](https://edrak4ai.com/en) |

PaintMind AI helps customers compare paint products, estimate wall paint quantities, inspect source references and explore synthetic cost examples. It combines a small sourced manufacturer catalog with FAISS retrieval, local language generation, structured parsing and deterministic arithmetic.

> **Data notice:** The catalog has six official-source product summaries. All prices are synthetic demonstration numbers, not real quotes or inventory. Unknown specifications are left blank.

## Why this project

Paint customers often know room dimensions and desired finish but lack a reliable way to connect those details to product data and package quantities. PaintMind makes its assumptions and references visible. If the needed data is not verified, it says so.

## V1.1 stability branch

This branch fixes product name matching, explicit zero openings, Arabic numbers, conversation updates and source rendering. The second stability pass adds field-level edits, read-only answers and multi-turn checks. The submitted `v1.0.0` tag remains unchanged. See the [stability report](docs/V1_1_STABILITY_REPORT.md) for the audit and live test results.

With Ollama running and the environment installed, use `.venv\Scripts\python.exe evaluate_stability.py` to run the live regression suite. It records each attempt in `results/v1_1_live.json`. Use `.venv\Scripts\python.exe trace_stability.py` to record the two original prompts through the pipeline.

For the second-pass live checks, run the following commands. Each output directory must be new so earlier attempts remain available.

```powershell
.venv\Scripts\python.exe evaluate_conversations.py --split development --output-dir results/local_run
.venv\Scripts\python.exe evaluate_conversations.py --split reliability --output-dir results/local_run
.venv\Scripts\python.exe evaluate_conversations.py --split heldout --output-dir results/local_run
```

The reliability split repeats the six-turn Arabic conversation three times in fresh sessions. The held-out split is reserved for evaluation. The JSON files record the expected and actual state and response after every turn. These checks require the local Ollama model and the multilingual embedding model described below.

## Features

- AI chat advisor with English and Arabic prompts when the local model is available.
- FAISS candidate search with lexical reranking over product summaries and painting guidance, with retrieved source references.
- Structured request extraction, session-level follow-up context and reset.
- Rectangular room wall-area, paint quantity range, package and synthetic cost calculations.
- Deterministic product comparison across sourced specifications.
- Product catalog and calculator that work even if the AI model cannot load.

## Course concepts and stack

The inspected course notebooks teach LangChain `PromptTemplate`/`LLMChain`, `StructuredOutputParser`, FAISS, Hugging Face embeddings and Transformers generation. PaintMind uses those patterns with Python 3.11, Streamlit and multilingual MiniLM embeddings. The app's generation backend is a locally installed Ollama Qwen3 4B model through an `LLMChain` adapter; an optional Transformers adapter is also in `src/chains.py`. Ollama lets the development machine run its already installed model after the Hugging Face weight download timed out. Deterministic Python functions perform arithmetic. The course README does not require an autonomous agent or fine-tuning, so neither is claimed. The full [course audit](docs/COURSE_AUDIT.md) distinguishes the course template from this project's brief.

## Architecture and workflow

```mermaid
flowchart LR
    U[Customer request] --> X[Extract requirements]
    X --> R[Retrieve FAISS context]
    D[Product CSV and guides] --> E[Chunk and embed]
    E --> R
    R --> F[Filter sourced products]
    F --> T[Python calculations]
    T --> G[Grounded answer chain]
    R --> G
    G --> P[Structured output parser]
    P --> UI[Streamlit response + references]
```

The knowledge base contains one document per catalog record plus the original guide, FAQ and demonstration policies. `CharacterTextSplitter` uses 500 characters and 80 overlap. `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` creates embeddings; FAISS searches candidates, then a lexical reranker selects six distinct source documents for chat. The Arabic name aliases are project-authored search aids. The assistant only emits recommendation cards assembled from products present in retrieved context. A `PromptTemplate` chain extracts request fields, then a second chain drafts the response wording. `StructuredOutputParser` validates each stage. Product reasons and application instructions in the final result are assembled from source records rather than model prose. Parsed dimensions flow to Python tools; the model does not calculate area, litres, packages or costs. Session state retains customer facts and can be reset. See [architecture details](docs/ARCHITECTURE.md).

## Dataset

The catalog contains **six** Jotun products, backed by official Egypt pages and one technical sheet. The [source manifest](data/source_manifest.csv) and [data notes](docs/DATA_SOURCES.md) record provenance and limitations. Only Fenomastic Wonderwall has a verified Egypt package list and explicit theoretical 7.6–12.7 m²/L range here. Eterna and ColourLast Matt show coverage figures on consumer pages with ambiguous units, so the calculator excludes them. Three Wonderwall example prices are kept separately in [demo_prices.csv](data/demo_prices.csv) and labeled synthetic.

## Install and run

Prerequisites include Python 3.11, [uv](https://docs.astral.sh/uv/getting-started/installation/), [Ollama](https://ollama.com/) running locally, and network access for the embedding and Ollama model downloads. The generation model is `qwen3:4b-q4_K_M`. Allow several GB of disk space and sufficient RAM to load it. No API key is required.

```powershell
git clone https://github.com/mohamedkhattab74/PaintMind-AI.git
cd PaintMind-AI
py -3.11 -m venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.lock
Copy-Item .env.example .env
ollama pull qwen3:4b-q4_K_M
.venv\Scripts\python.exe -m src.rag --build
.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS/Linux, use `python3.11 -m venv .venv` and `uv pip install --python .venv/bin/python -r requirements.lock`, then activate the environment and use `python` for the commands below. Start Ollama if it is not already running (`ollama serve`) before pulling the model. The `.env` file configures the local Ollama model and endpoint; no key is needed. `requirements.lock` pins the versions tested on Windows; `requirements.txt` lists the top-level compatible ranges. The FAISS index is rebuilt from checked-in records and written to `.cache/faiss` (ignored by Git). `app.py` builds an in-memory index for the AI tab on first use. Open the local URL printed by Streamlit. Model downloads may take time; the catalog and calculator remain useful immediately.

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe evaluate.py
.venv\Scripts\python.exe evaluate_live.py
.venv\Scripts\python.exe -m jupyter notebook notebooks/PaintMind_AI_Demo.ipynb
```

For the notebook, start Jupyter from the repository root. The optional live model cell is disabled by default; turn `RUN_LIVE_MODEL` on to run end-to-end examples with Ollama running. The checked-in notebook contains actual execution outputs for the remaining cells.

## Usage

Open the Streamlit URL printed in the terminal. Use the advisor to enter a customer request, inspect the source links and continue with a follow-up. Reset the conversation before starting a new customer. The catalog, comparison and calculator views work without a generation model. The calculator uses the selected product's verified coverage and package data where available.

### Example customer requests

- “My bedroom is 4 × 5 metres and the walls are 3 metres high. I want washable paint and my budget is 3000 EGP.”
- “Compare Fenomastic Wonderwall and Majestic Pure Color.”
- “عندي أوضة ٤ في ٥ متر وارتفاعها ٣ متر، عايز دهان قابل للغسيل.”

**Verified deterministic calculator example:** A 4 × 5 × 3 m room has 54 m² of gross wall area. With zero measured openings and two coats of Wonderwall, the conservative estimate is `108 / 7.6 = 14.21 L`; its optimistic bound is `108 / 12.7 = 8.50 L`. The package optimizer chooses one 10 L, one 3 L and two 1 L packages for 15 L purchased and a **synthetic 4,250 EGP** estimate, over the example 3,000 EGP budget. These values do not include primer, labor or surface waste. Live model wording is not claimed here.

## Project structure

```text
app.py                 Streamlit interface
src/                   catalog, RAG, chains, parser, memory, arithmetic
data/                  sourced product summaries, synthetic prices, guides, retrieval cases
notebooks/             instructor demonstration
tests/                 deterministic and parser tests
results/               recorded evaluation outputs
docs/                  audit, traceability, architecture, evaluation, final report
assets/screenshots/    genuine UI captures when available
```

## Testing, results and limits

The [evaluation report](docs/EVALUATION.md) records **29 passing tests**, **30/30 Hit@3 on an authored hybrid retrieval set**, and **three completed local-model interactions** in [live results](results/live_model_results.json). The retrieval score combines FAISS search and lexical reranking; it does not measure unfamiliar queries. The small live set includes English, a follow-up, and Egyptian Arabic; it does not establish general multilingual accuracy. The catalog is deliberately small; current product availability and color tint cannot be confirmed. Technical coverage varies by substrate, film thickness and application. Price numbers are educational examples. Future improvements include a larger manufacturer-verified catalog, current store price integration with authorization, and a broader labeled live multilingual evaluation.

## Demo and acknowledgments

Actual captures from the running application: [main interface](assets/screenshots/main.jpg), [recommendation and synthetic cost](assets/screenshots/recommendation-details.jpg), [calculator results](assets/screenshots/calculator-results.jpg), [product catalog](assets/screenshots/catalog.jpg), [comparison](assets/screenshots/comparison.jpg), [retrieved references](assets/screenshots/references.jpg), and [Egyptian Arabic chat](assets/screenshots/arabic-conversation.jpg). No video is included. Product facts are summarized from [Jotun's official sources](docs/DATA_SOURCES.md); linked technical sheets remain with Jotun. The MIT [license](LICENSE) applies to original project code and documentation, not Jotun's materials.

![PaintMind AI main interface](assets/screenshots/main.jpg)

![Live recommendation with sourced products and synthetic price](assets/screenshots/recommendation-details.jpg)
