"""Local embedding generation using Sentence Transformers.

All embeddings are computed strictly on this device (CPU / Apple Silicon MPS
if available). After the small model (~90 MB) is downloaded once to the local
Hugging Face cache, no document text is ever transmitted over the network.
"""

from __future__ import annotations

import logging
from typing import List, Optional

from app.config import EMBEDDING_MODEL

logger = logging.getLogger(__name__)


class LocalEmbeddingService:
    """Lazy-loading wrapper around a local SentenceTransformer model."""

    def __init__(self, model_name: str = EMBEDDING_MODEL) -> None:
        self.model_name = model_name
        self._model = None

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def _load_model(self):
        """Load the embedding model into memory on first use."""
        if self._model is not None:
            return self._model

        from sentence_transformers import SentenceTransformer

        # Prefer offline cache first so we do not trigger unnecessary network calls
        # when the model is already cached on disk.
        try:
            self._model = SentenceTransformer(
                self.model_name,
                device="cpu",  # Keep GPU/unified memory free for Ollama on 8 GB M3
                local_files_only=True,
            )
            logger.info("Loaded cached local embedding model: %s", self.model_name)
        except Exception:
            logger.info(
                "Embedding model '%s' not found in local cache; downloading once.",
                self.model_name,
            )
            self._model = SentenceTransformer(self.model_name, device="cpu")
        return self._model

    def embed_texts(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """Generate normalized float vectors for a batch of texts."""
        if not texts:
            return []
        model = self._load_model()
        vectors = model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,  # Makes cosine distance fast and consistent.
        )
        return [vec.tolist() for vec in vectors]

    def embed_query(self, query: str) -> List[float]:
        """Generate a normalized embedding vector for a single user query."""
        return self.embed_texts([query])[0]

    def warm_up(self) -> dict:
        """Ensure the model is loaded and return basic metadata."""
        model = self._load_model()
        dim: Optional[int] = None
        if hasattr(model, "get_sentence_embedding_dimension"):
            dim = model.get_sentence_embedding_dimension()
        return {
            "model_name": self.model_name,
            "dimensions": dim,
            "device": "cpu",
            "loaded": True,
        }
