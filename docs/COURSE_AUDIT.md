# Course workspace audit

Audited 2026-12-31. The parent `README.md` was read in full before implementation. It is a Tips Hindawi June–July 2026 submission template, with fields for participant, project, GitHub username, overview, features, technologies, installation, usage, demo, results, future improvements and license. It gives no grading rubric, required model/provider, or required library versions. It says the GitHub repository is the official submission. The parent README and notebooks remain untouched.

## Materials inspected

| File | Relevant teaching |
| --- | --- |
| `update-rag.ipynb` | `PyPDFLoader`, `CharacterTextSplitter`, Hugging Face embeddings, FAISS, Transformers model, retrieval |
| `Update_Chaining.ipynb` | `PromptTemplate`, `LLMChain`, local Transformers wrapper |
| `Update_OutputParser (1).ipynb`, `Lab_3.ipynb`, `Lab_3_Final.ipynb` | `ResponseSchema`, `StructuredOutputParser`, parsing errors |
| `Lab 1/*.ipynb`, `Lab 1/Lect2_codes copy.ipynb` | Transformers pipelines, multilingual examples, model loading |
| `fine-tune-summary (1).ipynb`, `FineTuning_NewKnowledge.ipynb` | LoRA/PEFT and Unsloth fine-tuning exercises; no evidence fine-tuning is required for the final project |

No other course documents or dependency lockfile were present. The RAG lab names `faiss-cpu`, `langchain-community`, `langchain-huggingface`, `sentence-transformers`, `transformers==4.52.4`, and `torch`; the parser lab uses `langchain-classic`. The notebooks contain different ad-hoc install commands, not one validated environment. Python 3.11 and 3.13 are installed; the shell's `python` alias does not resolve to a real interpreter, so `py -3.11` is used locally.

## Alignment decision

Use the taught FAISS and Hugging Face embedding pattern with a small, original structured knowledge base. Use taught `PromptTemplate`, `LLMChain` and `StructuredOutputParser` for live generation. The development machine has a local Ollama Qwen3 model; an attempt to download Transformers generation weights from Hugging Face timed out, so the app uses Ollama behind the course-style `LLMChain` adapter. A Transformers adapter remains available for other environments. A deterministic tool workflow performs arithmetic. Do not label it an autonomous agent: the reviewed materials do not establish an agent/tool-calling lab. Conversation state is implemented explicitly per Streamlit session; there is no memory lab in the inspected notebooks. Fine-tuning is omitted because the course README does not require it and changing catalog data is suited to retrieval.

## Submission requirements distinguished

The parent README requires a project-specific repository presentation and GitHub submission, but states no measurable grading criteria. The detailed PaintMind brief supplies the feature, evaluation, documentation, and publication goals. Those are tracked separately in `REQUIREMENTS_TRACEABILITY.md`.
