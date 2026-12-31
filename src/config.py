from pathlib import Path
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DATA = ROOT / "data"
INDEX = ROOT / ".cache" / "faiss"
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
GENERATION_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
OLLAMA_MODEL = os.getenv("PAINTMIND_OLLAMA_MODEL", "qwen3:4b-q4_K_M")
OLLAMA_ENDPOINT = os.getenv("PAINTMIND_OLLAMA_ENDPOINT", "http://127.0.0.1:11434/api/generate")
CHUNK_SIZE = 500
CHUNK_OVERLAP = 80
