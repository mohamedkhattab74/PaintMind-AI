# Architecture

```mermaid
flowchart LR
    U[Customer] --> UI[Streamlit]
    UI --> C[Prompt chain: extract facts]
    C --> M[Per-session memory]
    C --> R[FAISS retrieval]
    KB[CSV catalog + guides] --> E[Chunks + multilingual embeddings]
    E --> R
    R --> F[Source-filtered products]
    F --> T[Python calculation tools]
    T --> A[Prompt chain: grounded answer]
    R --> A
    A --> P[Structured parser]
    P --> UI
```

`src/rag.py` builds documents from project-owned summaries and guidance, splits at 500 characters with 80-character overlap, embeds using `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, searches FAISS candidates, and reranks distinct source documents by lexical overlap. Project-authored Arabic product-name aliases aid retrieval and are not manufacturer specifications. Chat returns six references; evaluation checks the top three. The vector store is rebuilt from checked-in data; the generated index is ignored by Git. Retrieved product IDs are filtered by explicit customer preferences. `src/tools.py` supplies all numerical results. A locally installed Ollama `qwen3:4b-q4_K_M` model runs the two `LLMChain` prompts, and the taught `StructuredOutputParser` parses both responses. An optional Transformers adapter is present for environments that can download `Qwen/Qwen2.5-0.5B-Instruct`. Ollama was chosen for the app because the model is already installed on the development machine and the Hugging Face weight download timed out. Parsing and numeric failures become visible UI errors. The UI's catalog and calculator do not depend on model availability.

The workflow is deterministic in tool selection. No autonomous agent is claimed. Per-browser Streamlit session state stores recent turns and extracted requirements. No conversation is saved to disk or shared between sessions.
