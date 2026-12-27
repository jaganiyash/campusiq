"""Local persistent vector database powered by ChromaDB.

Stores chunk text, local embeddings, and page-level metadata entirely on disk
inside `data/chroma_db/`. Uses cosine distance so similarity scores lie in
roughly [0.0, 1.0].
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import chromadb
from chromadb.config import Settings

from app.config import CHROMA_PERSIST_DIR, DEFAULT_COLLECTION_NAME
from app.document_processor import TextChunk


class LocalVectorStore:
    """Thin, beginner-friendly wrapper around a persistent ChromaDB collection."""

    def __init__(
        self,
        persist_dir: Path | str = CHROMA_PERSIST_DIR,
        collection_name: str = DEFAULT_COLLECTION_NAME,
    ) -> None:
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name

        # Disable Chroma telemetry to minimize external network traffic.
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(
        self,
        chunks: List[TextChunk],
        embeddings: List[List[float]],
        batch_size: int = 128,
    ) -> int:
        """Insert document chunks and their embeddings in safe batches."""
        if not chunks:
            return 0
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks and embeddings must match.")

        total = len(chunks)
        for start in range(0, total, batch_size):
            end = min(start + batch_size, total)
            batch_chunks = chunks[start:end]
            batch_embs = embeddings[start:end]

            self.collection.upsert(
                ids=[c.chunk_id for c in batch_chunks],
                documents=[c.text for c in batch_chunks],
                embeddings=batch_embs,
                metadatas=[c.to_metadata() for c in batch_chunks],
            )
        return total

    def query(
        self,
        query_embedding: List[float],
        top_k: int = 4,
        doc_id: Optional[str] = None,
    ) -> List[Dict[str, object]]:
        """Retrieve the top-k most similar passages from ChromaDB."""
        total_items = self.count()
        if total_items == 0:
            return []

        n_results = min(max(1, top_k), total_items)
        where_filter = {"doc_id": doc_id} if doc_id else None

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        ids = (results.get("ids") or [[]])[0]
        docs = (results.get("documents") or [[]])[0]
        metas = (results.get("metadatas") or [[]])[0]
        dists = (results.get("distances") or [[]])[0]

        formatted: List[Dict[str, object]] = []
        for chunk_id, text, meta, dist in zip(ids, docs, metas, dists):
            # Chroma cosine distance = 1 - cosine_similarity.
            similarity = max(0.0, min(1.0, 1.0 - float(dist)))
            meta = meta or {}
            formatted.append(
                {
                    "chunk_id": chunk_id,
                    "doc_id": str(meta.get("doc_id", "unknown")),
                    "doc_name": str(meta.get("doc_name", "Unknown document")),
                    "page_number": int(meta.get("page_number", 0)),
                    "printed_page": (
                        int(meta["printed_page"])
                        if int(meta.get("printed_page", 0) or 0) > 0
                        else None
                    ),
                    "chunk_index": int(meta.get("chunk_index", 0)),
                    "token_count": int(meta.get("token_count", 0)),
                    "text": text or "",
                    "distance": round(float(dist), 4),
                    "similarity": round(similarity, 4),
                }
            )

        formatted.sort(key=lambda item: float(item["similarity"]), reverse=True)
        return formatted

    def delete_document(self, doc_id: str) -> int:
        """Delete all chunks belonging to a specific document ID."""
        existing = self.collection.get(where={"doc_id": doc_id}, include=[])
        ids = existing.get("ids") or []
        if ids:
            self.collection.delete(ids=ids)
        return len(ids)

    def reset_collection(self) -> None:
        """Drop and recreate the collection cleanly (used when rebuilding the index)."""
        try:
            self.client.delete_collection(name=self.collection_name)
        except Exception:
            pass
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        """Return total number of stored chunks in the collection."""
        return int(self.collection.count())

    def count_by_document(self, doc_id: str) -> int:
        """Return chunk count for one document."""
        res = self.collection.get(where={"doc_id": doc_id}, include=[])
        return len(res.get("ids") or [])
