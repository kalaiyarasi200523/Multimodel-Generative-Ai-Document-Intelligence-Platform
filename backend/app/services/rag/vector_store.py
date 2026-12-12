import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from app.core.config import get_settings


class LocalSemanticHashingEmbedder:
    """Fast, pure-NumPy L2-normalized word unigram + bigram + char-trigram hashing embedder."""

    def __init__(self, dim: int = 1024) -> None:
        self.dim = dim

    def transform(self, texts: List[str]) -> np.ndarray:
        mat = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row_idx, text in enumerate(texts):
            tokens = re.findall(r"[a-z0-9$€£%]{2,}", (text or "").lower())
            features: List[tuple[str, float]] = []
            for t in tokens:
                features.append((f"w:{t}", 1.0))
                if len(t) >= 4:
                    for i in range(len(t) - 2):
                        features.append((f"c:{t[i:i+3]}", 0.45))
            for i in range(len(tokens) - 1):
                features.append((f"b:{tokens[i]}_{tokens[i+1]}", 1.25))
            for feat, weight in features:
                digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=4).digest()
                bucket = int.from_bytes(digest, "little") % self.dim
                mat[row_idx, bucket] += weight
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return mat / norms

_SENTENCE_MODEL = None
_SENTENCE_MODEL_TRIED = False
_CHROMA_CLIENT = None
_CHROMA_TRIED = False


def _get_sentence_model():
    global _SENTENCE_MODEL, _SENTENCE_MODEL_TRIED
    if _SENTENCE_MODEL_TRIED:
        return _SENTENCE_MODEL
    _SENTENCE_MODEL_TRIED = True
    settings = get_settings()
    if settings.EMBEDDING_PROVIDER == "hashing":
        return None
    try:
        from sentence_transformers import SentenceTransformer

        _SENTENCE_MODEL = SentenceTransformer(settings.EMBEDDING_MODEL)
    except Exception:
        _SENTENCE_MODEL = None
    return _SENTENCE_MODEL


class PersistentVectorStore:
    """Persistent vector store supporting ChromaDB when available and disk-backed NumPy+JSON store otherwise."""

    def __init__(self) -> None:
        settings = get_settings()
        self.base_dir = Path(settings.VECTOR_DB_DIR)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.meta_path = self.base_dir / "chunks_index.json"
        self.vec_path = self.base_dir / "embeddings.npy"
        self._vectorizer = LocalSemanticHashingEmbedder(dim=1024)
        self._chroma_collection = self._try_init_chroma()
        self._records: List[Dict[str, Any]] = []
        self._matrix: Optional[np.ndarray] = None
        if self._chroma_collection is None:
            self._load_local()

    def _try_init_chroma(self):
        global _CHROMA_CLIENT, _CHROMA_TRIED
        if _CHROMA_TRIED:
            return _CHROMA_CLIENT
        _CHROMA_TRIED = True
        try:
            import chromadb

            client = chromadb.PersistentClient(path=str(self.base_dir / "chroma"))
            _CHROMA_CLIENT = client.get_or_create_collection(
                name="docusphere_chunks",
                metadata={"hnsw:space": "cosine"},
            )
        except Exception:
            _CHROMA_CLIENT = None
        return _CHROMA_CLIENT

    @property
    def vector_db_backend(self) -> str:
        return "ChromaDB (Persistent)" if self._chroma_collection is not None else "Persistent Disk Vector Store (NumPy + Cosine)"

    @property
    def embedding_backend(self) -> str:
        if _get_sentence_model() is not None:
            return f"SentenceTransformers ({get_settings().EMBEDDING_MODEL})"
        return "Local Semantic Hashing Vectorizer (1024-d L2 + N-gram)"

    def _embed_texts(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 1024), dtype=np.float32)
        model = _get_sentence_model()
        if model is not None:
            vecs = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            return np.asarray(vecs, dtype=np.float32)
        return self._vectorizer.transform(texts)

    def _load_local(self) -> None:
        if self.meta_path.exists() and self.vec_path.exists():
            try:
                self._records = json.loads(self.meta_path.read_text(encoding="utf-8"))
                self._matrix = np.load(self.vec_path)
                if len(self._records) != (self._matrix.shape[0] if self._matrix.ndim == 2 else 0):
                    self._records = []
                    self._matrix = None
            except Exception:
                self._records = []
                self._matrix = None

    def _save_local(self) -> None:
        self.meta_path.write_text(json.dumps(self._records, ensure_ascii=False), encoding="utf-8")
        if self._matrix is not None and len(self._records) > 0:
            np.save(self.vec_path, self._matrix)
        elif self.vec_path.exists():
            self.vec_path.unlink()

    def upsert_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        if not chunks:
            return
        texts = [c["content"] for c in chunks]
        embeddings = self._embed_texts(texts)

        if self._chroma_collection is not None:
            ids = [c["chunk_uid"] for c in chunks]
            metadatas = [
                {
                    "document_id": int(c["document_id"]),
                    "document_name": str(c["document_name"]),
                    "page_number": int(c["page_number"]),
                    "section_title": str(c["section_title"]),
                    "chunk_type": str(c.get("chunk_type", "text")),
                }
                for c in chunks
            ]
            self._chroma_collection.upsert(
                ids=ids,
                embeddings=embeddings.tolist(),
                documents=texts,
                metadatas=metadatas,
            )
            return

        # Local disk-backed vector store
        existing_by_uid = {r["chunk_uid"]: idx for idx, r in enumerate(self._records)}
        new_records = []
        new_vecs = []
        for idx, c in enumerate(chunks):
            rec = {
                "chunk_uid": c["chunk_uid"],
                "document_id": int(c["document_id"]),
                "document_name": str(c["document_name"]),
                "page_number": int(c["page_number"]),
                "section_title": str(c["section_title"]),
                "chunk_type": str(c.get("chunk_type", "text")),
                "content": c["content"],
            }
            if c["chunk_uid"] in existing_by_uid and self._matrix is not None:
                pos = existing_by_uid[c["chunk_uid"]]
                self._records[pos] = rec
                self._matrix[pos] = embeddings[idx]
            else:
                new_records.append(rec)
                new_vecs.append(embeddings[idx])

        if new_records:
            self._records.extend(new_records)
            stacked = np.vstack(new_vecs)
            if self._matrix is None or self._matrix.size == 0:
                self._matrix = stacked
            else:
                self._matrix = np.vstack([self._matrix, stacked])
        self._save_local()

    def delete_document(self, document_id: int) -> None:
        if self._chroma_collection is not None:
            try:
                self._chroma_collection.delete(where={"document_id": int(document_id)})
            except Exception:
                pass
            return

        if not self._records:
            return
        keep_indices = [i for i, r in enumerate(self._records) if r.get("document_id") != int(document_id)]
        self._records = [self._records[i] for i in keep_indices]
        if self._matrix is not None and keep_indices:
            self._matrix = self._matrix[keep_indices]
        else:
            self._matrix = None
        self._save_local()

    def query(
        self,
        query_text: str,
        top_k: int = 8,
        document_ids: Optional[List[int]] = None,
    ) -> List[Dict[str, Any]]:
        if not query_text.strip():
            return []

        q_vec = self._embed_texts([query_text])[0]
        query_terms = [t for t in re.findall(r"[a-z0-9$€£%]{2,}", query_text.lower()) if t not in {"the", "and", "for", "with", "what", "when", "where", "which", "how", "are", "was", "were", "that", "this", "from", "into", "about"}]

        if self._chroma_collection is not None:
            where = None
            if document_ids:
                if len(document_ids) == 1:
                    where = {"document_id": int(document_ids[0])}
                else:
                    where = {"document_id": {"$in": [int(d) for d in document_ids]}}
            res = self._chroma_collection.query(
                query_embeddings=[q_vec.tolist()],
                n_results=max(top_k * 2, 10),
                where=where,
                include=["documents", "metadatas", "distances"],
            )
            hits: List[Dict[str, Any]] = []
            ids = (res.get("ids") or [[]])[0]
            docs = (res.get("documents") or [[]])[0]
            metas = (res.get("metadatas") or [[]])[0]
            dists = (res.get("distances") or [[]])[0]
            for cid, text_val, meta, dist in zip(ids, docs, metas, dists):
                sem_score = max(0.0, 1.0 - float(dist))
                lex_score = self._lexical_score(query_terms, text_val)
                combined = round(0.65 * sem_score + 0.35 * lex_score, 4)
                hits.append(
                    {
                        "chunk_uid": cid,
                        "document_id": meta["document_id"],
                        "document_name": meta["document_name"],
                        "page_number": meta["page_number"],
                        "section_title": meta["section_title"],
                        "chunk_type": meta.get("chunk_type", "text"),
                        "content": text_val,
                        "semantic_score": round(sem_score, 4),
                        "lexical_score": round(lex_score, 4),
                        "score": combined,
                    }
                )
            hits.sort(key=lambda x: x["score"], reverse=True)
            return hits[:top_k]

        if not self._records or self._matrix is None or self._matrix.size == 0:
            return []

        allowed = set(int(d) for d in document_ids) if document_ids else None
        indices = [
            i for i, r in enumerate(self._records)
            if allowed is None or r["document_id"] in allowed
        ]
        if not indices:
            return []

        sub_matrix = self._matrix[indices]
        sem_scores = sub_matrix @ q_vec

        hits = []
        for local_i, rec_i in enumerate(indices):
            rec = self._records[rec_i]
            sem = float(max(0.0, sem_scores[local_i]))
            lex = self._lexical_score(query_terms, rec["content"])
            combined = round(0.60 * sem + 0.40 * lex, 4)
            hits.append(
                {
                    **rec,
                    "semantic_score": round(sem, 4),
                    "lexical_score": round(lex, 4),
                    "score": combined,
                }
            )
        hits.sort(key=lambda x: x["score"], reverse=True)
        return hits[:top_k]

    @staticmethod
    def _lexical_score(query_terms: List[str], content: str) -> float:
        if not query_terms:
            return 0.0
        lower = content.lower()
        hits = sum(1 for t in query_terms if t in lower)
        return min(1.0, hits / max(len(query_terms), 1))


_VECTOR_STORE: Optional[PersistentVectorStore] = None


def get_vector_store() -> PersistentVectorStore:
    global _VECTOR_STORE
    if _VECTOR_STORE is None:
        _VECTOR_STORE = PersistentVectorStore()
    return _VECTOR_STORE
