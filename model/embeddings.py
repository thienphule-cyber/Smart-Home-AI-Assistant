"""Text embeddings through Ollama."""

import httpx
import numpy as np

import config
from model.llm import OllamaError

# Qwen3 embedding models expect an instruction on queries, not on documents
QUERY_TASK = "Given a user question, retrieve relevant passages that answer it"


def embed_texts(texts: list[str]) -> np.ndarray:
    """Embed document chunks. Returns an array of shape (len(texts), dim)."""
    if not texts:
        return np.empty((0, 0), dtype=np.float32)

    try:
        response = httpx.post(
            f"{config.OLLAMA_URL}/api/embed",
            json={"model": config.EMBED_MODEL, "input": texts},
            timeout=config.REQUEST_TIMEOUT,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise OllamaError(f"Embedding request failed: {exc}") from exc

    return np.array(response.json()["embeddings"], dtype=np.float32)


def embed_query(query: str) -> np.ndarray:
    """Embed a single user question."""
    return embed_texts([f"Instruct: {QUERY_TASK}\nQuery: {query}"])[0]