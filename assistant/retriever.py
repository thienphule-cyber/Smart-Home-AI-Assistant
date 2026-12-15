"""Loads knowledge, builds the vector index and finds relevant chunks."""

import json
from pathlib import Path

import numpy as np
from pypdf import PdfReader

import config
from model.embeddings import embed_query, embed_texts


def split_text(text: str, size: int, overlap: int) -> list[str]:
    """Split long text into overlapping pieces."""
    text = text.strip()
    step = max(size - overlap, 1)
    pieces = []
    start = 0
    while start < len(text):
        pieces.append(text[start : start + size])
        if start + size >= len(text):
            break
        start += step
    return pieces


def load_json_chunks() -> list[dict]:
    """Each JSON entry becomes one chunk."""
    chunks = []
    for path in sorted(config.KNOWLEDGE_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        sources = data.get("sources", {})
        for entry in data.get("entries", []):
            chunks.append(
                {
                    "title": entry["title"],
                    "keywords": entry.get("keywords", []),
                    "content": entry["content"],
                    "source": sources.get(entry.get("source")),
                }
            )
    return chunks


def read_document(path: Path) -> str:
    """Extract text from a PDF, TXT or Markdown file."""
    if path.suffix.lower() == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return path.read_text(encoding="utf-8", errors="ignore")


def load_document_chunks() -> list[dict]:
    """Split manuals and datasheets into chunks."""
    if not config.DOCUMENTS_DIR.exists():
        return []

    chunks = []
    for path in sorted(config.DOCUMENTS_DIR.rglob("*")):
        if path.suffix.lower() not in {".pdf", ".txt", ".md"}:
            continue
        pieces = split_text(read_document(path), config.CHUNK_SIZE, config.CHUNK_OVERLAP)
        for number, piece in enumerate(pieces, start=1):
            chunks.append(
                {
                    "title": f"{path.name} (part {number})",
                    "keywords": [],
                    "content": piece,
                    "source": path.name,
                }
            )
    return chunks


def build_index(embed_fn=embed_texts, index_file: Path = config.INDEX_FILE) -> int:
    """Embed all chunks and save them. Returns the number of chunks."""
    chunks = load_json_chunks() + load_document_chunks()
    texts = [
        f"{c['title']}\n{', '.join(c['keywords'])}\n{c['content']}" for c in chunks
    ]

    vectors = []
    for i in range(0, len(texts), 16):  # Small batches to limit memory use
        vectors.extend(embed_fn(texts[i : i + 16]).tolist())

    index_file.parent.mkdir(parents=True, exist_ok=True)
    index_file.write_text(
        json.dumps({"model": config.EMBED_MODEL, "chunks": chunks, "vectors": vectors}),
        encoding="utf-8",
    )
    return len(chunks)


class Retriever:
    """Cosine similarity search over the saved index."""

    def __init__(self, index_file: Path = config.INDEX_FILE, embed_fn=embed_query):
        self.embed_fn = embed_fn
        self.chunks = []
        self.vectors = np.empty((0, 0), dtype=np.float32)

        if not index_file.exists():
            return  # General chat still works without an index

        data = json.loads(index_file.read_text(encoding="utf-8"))
        if data["model"] != config.EMBED_MODEL:
            raise ValueError("Embedding model changed. Rebuild the index.")
        self.chunks = data["chunks"]
        self.vectors = np.array(data["vectors"], dtype=np.float32)

    def search(
        self,
        query: str,
        top_k: int = config.TOP_K,
        min_score: float = config.MIN_SCORE,
    ) -> list[dict]:
        """Return the most relevant chunks, best first."""
        if not self.chunks:
            return []

        q = self.embed_fn(query)
        norms = np.linalg.norm(self.vectors, axis=1) * np.linalg.norm(q)
        scores = self.vectors @ q / np.where(norms == 0, 1, norms)

        best = np.argsort(scores)[::-1][:top_k]
        return [
            {**self.chunks[i], "score": float(scores[i])}
            for i in best
            if scores[i] >= min_score
        ]