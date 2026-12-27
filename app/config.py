"""Central configuration for CampusIQ.

All runtime settings are loaded from environment variables (with safe local
defaults) so every path, model name, and RAG parameter lives in one place.
No paid or cloud API keys are used anywhere in this project.
"""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve the repository root directory (campusiq/).
BASE_DIR: Path = Path(__file__).resolve().parent.parent

# Load optional .env overrides if present.
load_dotenv(BASE_DIR / ".env")


def _resolve_path(env_key: str, default_relative: str) -> Path:
    """Resolve a path relative to BASE_DIR unless an absolute path is given."""
    raw = os.getenv(env_key, default_relative)
    path = Path(raw)
    return path if path.is_absolute() else (BASE_DIR / path).resolve()


# Local directories for persistent data (all ignored by git).
DATA_DIR: Path = BASE_DIR / "data"
UPLOAD_DIR: Path = _resolve_path("UPLOAD_DIR", "data/uploads")
CHROMA_PERSIST_DIR: Path = _resolve_path("CHROMA_PERSIST_DIR", "data/chroma_db")
LOG_DIR: Path = DATA_DIR / "logs"
CHAT_LOG_PATH: Path = _resolve_path("CHAT_LOG_PATH", "data/logs/query_history.jsonl")
DOC_REGISTRY_PATH: Path = DATA_DIR / "document_registry.json"

# Bundled public academic documents and evaluation/research artifacts.
DOCUMENTS_DIR: Path = BASE_DIR / "documents"
EVALUATION_DIR: Path = BASE_DIR / "evaluation"
RESEARCH_DIR: Path = BASE_DIR / "research"

# Ensure local runtime directories exist.
for _directory in (DATA_DIR, UPLOAD_DIR, CHROMA_PERSIST_DIR, LOG_DIR):
    _directory.mkdir(parents=True, exist_ok=True)

# Local LLM settings (Ollama runs strictly on localhost).
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen3:1.7b")
OLLAMA_TIMEOUT_SECONDS: int = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))

# Local embedding model (Sentence Transformers, downloaded once and cached locally).
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# FastAPI backend server settings.
BACKEND_HOST: str = os.getenv("BACKEND_HOST", "127.0.0.1")
BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "8000"))
BACKEND_URL: str = os.getenv("BACKEND_URL", f"http://{BACKEND_HOST}:{BACKEND_PORT}").rstrip("/")

# RAG pipeline defaults (token-based chunking with tiktoken cl100k_base).
DEFAULT_CHUNK_SIZE: int = int(os.getenv("DEFAULT_CHUNK_SIZE", "500"))
DEFAULT_CHUNK_OVERLAP: int = int(os.getenv("DEFAULT_CHUNK_OVERLAP", "100"))
DEFAULT_TOP_K: int = int(os.getenv("DEFAULT_TOP_K", "4"))

# Transparent retrieval similarity thresholds used ONLY for qualitative evidence labels.
# Note: These are heuristic cosine-similarity cutoffs (NOT calibrated probabilities).
STRONG_EVIDENCE_THRESHOLD: float = 0.55
MODERATE_EVIDENCE_THRESHOLD: float = 0.35
MIN_RETRIEVAL_SCORE: float = 0.28

# Default ChromaDB collection name.
DEFAULT_COLLECTION_NAME: str = "campusiq_documents"

# Model metadata shown in the About / Technical Details page.
MODEL_METADATA = {
    "name": OLLAMA_MODEL,
    "family": "Qwen3 (Alibaba Cloud)",
    "total_parameters": "1.7B (HF card; 1.4B non-embedding) / 2.0B reported by Ollama metadata",
    "quantization": "Q4_K_M (Ollama default, 1.4 GB)",
    "license": "Apache 2.0",
    "context_window": "Up to 40,960 tokens (RAG uses 4,096 for 8 GB RAM)",
    "runtime": "Ollama (127.0.0.1:11434, local inference only)",
    "embedding_model": EMBEDDING_MODEL,
    "embedding_dimensions": 384,
}

# Strict grounded system prompt required by the assignment.
SYSTEM_PROMPT: str = """You are CampusIQ, an academic document assistant.

Answer questions using only the supplied document context.

Rules:
1. Never invent information.
2. Never use outside knowledge as if it came from the document.
3. If the answer is unavailable, explicitly say that the information could not be found in the uploaded document.
4. Keep answers clear and easy to understand.
5. Include the page number for every important factual claim.
6. Distinguish direct document statements from reasonable interpretations.
7. Do not fabricate page references.
8. If the retrieved passages are insufficient, say so."""

# Additional instruction appended when the user toggles "Explain Simply".
SIMPLE_EXPLAIN_INSTRUCTION: str = (
    "\n\nStyle note: Explain the answer in simple, beginner-friendly language "
    "suitable for a first-year undergraduate student. Do NOT add any outside "
    "facts, analogies that invent curriculum details, or unstated claims. "
    "Still cite page numbers for every factual statement."
)
