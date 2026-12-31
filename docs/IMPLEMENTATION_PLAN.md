# Implementation plan

1. Preserve the course workspace and build an isolated `project/` repository.
2. Record a small catalog from official manufacturer pages, with unavailable fields blank and separate synthetic demonstration prices.
3. Implement validated arithmetic tools, document loading, chunking, multilingual embeddings, FAISS retrieval, optional local Transformers generation, structured parsing, and per-session conversation state.
4. Build a Streamlit catalog, calculator, and chat UI. Calculators and catalog must work without downloading a model.
5. Add a notebook that imports the actual source modules, deterministic tests, retrieval evaluation, and honest reports of which live-model checks could run.
6. Run tests, inspect the app, audit repository contents and credentials, then publish if authenticated access exists. Verify from a clean clone where possible.

The AI path needs an embedding-model download and a locally available Ollama generation model. It is treated as a separate runtime capability and never replaced by a canned answer presented as model output.
