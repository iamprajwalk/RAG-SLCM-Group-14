"""Persistent local vector index with keyword/vector rank fusion."""
import json
import os
import re
import threading
from dataclasses import asdict
from pathlib import Path

# Keep downloaded model files with the ignored local index, not in a protected
# home-directory cache. Hugging Face reads this setting during import.
os.environ.setdefault("HF_HOME", str(Path(os.getenv("RAG_DATA_DIR", "data")).resolve() / "model_cache"))

import faiss
import numpy as np
from fastembed import TextEmbedding
from rank_bm25 import BM25Okapi

from .chunking import Chunk


def tokens(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


class SearchIndex:
    def __init__(self, directory: Path, model_name: str, embedder=None):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.model_name = model_name
        self._embedder = embedder
        self._lock = threading.RLock()
        self.chunks: list[Chunk] = []
        self.vectors: np.ndarray | None = None
        self.faiss_index = None
        self.bm25 = None
        self._load()

    @property
    def embedder(self):
        if self._embedder is None:
            self._embedder = TextEmbedding(model_name=self.model_name,
                cache_dir=str(Path(os.getenv("RAG_DATA_DIR", "data")) / "model_cache"))
        return self._embedder

    def _encode(self, texts: list[str]) -> np.ndarray:
        model = self.embedder
        encoded = model.encode(texts) if hasattr(model, "encode") else list(model.embed(texts))
        vectors = np.asarray(encoded, dtype="float32")
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)
        faiss.normalize_L2(vectors)
        return vectors

    def _rebuild(self) -> None:
        if not self.chunks:
            self.faiss_index = None
            self.bm25 = None
            return
        assert self.vectors is not None
        self.faiss_index = faiss.IndexFlatIP(self.vectors.shape[1])
        self.faiss_index.add(self.vectors)
        self.bm25 = BM25Okapi([tokens(c.text) for c in self.chunks])

    def _load(self) -> None:
        manifest = self.directory / "chunks.json"
        vector_file = self.directory / "vectors.npy"
        if not manifest.exists():
            return
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        if payload["model"] != self.model_name:
            raise ValueError("Embedding model changed. Use a new RAG_DATA_DIR or rebuild the index.")
        self.chunks = [Chunk(**item) for item in payload["chunks"]]
        self.vectors = np.load(vector_file, allow_pickle=False)
        if len(self.chunks) != len(self.vectors):
            raise ValueError("Saved index is incomplete")
        self._rebuild()

    def add(self, chunks: list[Chunk], source: str) -> int:
        if not chunks:
            return 0
        with self._lock:
            kept = [(chunk, vector) for chunk, vector in zip(
                self.chunks, self.vectors if self.vectors is not None else [])
                if chunk.source != source]
            old_chunks = [item[0] for item in kept]
            old_vectors = np.stack([item[1] for item in kept]) if kept else None
            new_vectors = self._encode([chunk.text for chunk in chunks])
            if old_vectors is not None and old_vectors.shape[1] != new_vectors.shape[1]:
                raise ValueError("Embedding dimensions changed")
            self.chunks = old_chunks + chunks
            self.vectors = np.vstack([old_vectors, new_vectors]) if old_vectors is not None else new_vectors
            self._rebuild()
            self._save()
        return len(chunks)

    def _save(self) -> None:
        vector_tmp = self.directory / "vectors.tmp.npy"
        manifest_tmp = self.directory / "chunks.tmp.json"
        np.save(vector_tmp, self.vectors, allow_pickle=False)
        manifest_tmp.write_text(json.dumps({"model": self.model_name,
            "chunks": [asdict(chunk) for chunk in self.chunks]}, ensure_ascii=False), encoding="utf-8")
        os.replace(vector_tmp, self.directory / "vectors.npy")
        os.replace(manifest_tmp, self.directory / "chunks.json")

    def search(self, query: str, limit: int = 5) -> list[Chunk]:
        if not query.strip() or limit < 1:
            return []
        with self._lock:
            if not self.chunks:
                return []
            candidate_count = min(len(self.chunks), max(limit * 4, 20))
            _, vector_ids = self.faiss_index.search(self._encode([query]), candidate_count)
            keyword_scores = self.bm25.get_scores(tokens(query))
            keyword_ids = np.argsort(-keyword_scores)[:candidate_count]
            # Reciprocal rank fusion balances semantic and exact term matches.
            scores: dict[int, float] = {}
            for ranking in (vector_ids[0], keyword_ids):
                for rank, item in enumerate(ranking):
                    item = int(item)
                    if item >= 0:
                        scores[item] = scores.get(item, 0.0) + 1 / (60 + rank + 1)
            ranked = sorted(scores, key=lambda item: (-scores[item], item))[:limit]
            return [self.chunks[item] for item in ranked]
