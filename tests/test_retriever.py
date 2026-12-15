"""Unit tests for the retriever. Ollama is not required."""

import json

import numpy as np
import pytest

import config
from assistant.retriever import Retriever, build_index, split_text

WORDS = ["zigbee", "matter"]


def fake_vector(text: str) -> np.ndarray:
    return np.array([text.lower().count(w) for w in WORDS], dtype=np.float32)


def fake_embed_texts(texts: list[str]) -> np.ndarray:
    return np.array([fake_vector(t) for t in texts])


@pytest.fixture
def index_file(tmp_path, monkeypatch):
    knowledge = {
        "sources": {"ref": "https://example.com"},
        "entries": [
            {"title": "Zigbee", "content": "Zigbee mesh.", "source": "ref"},
            {"title": "Matter", "content": "Matter standard.", "source": None},
        ],
    }
    (tmp_path / "test.json").write_text(json.dumps(knowledge), encoding="utf-8")
    monkeypatch.setattr(config, "KNOWLEDGE_DIR", tmp_path)
    monkeypatch.setattr(config, "DOCUMENTS_DIR", tmp_path / "documents")

    path = tmp_path / "data" / "index.json"
    assert build_index(embed_fn=fake_embed_texts, index_file=path) == 2
    return path


def test_finds_relevant_chunk_and_source(index_file):
    results = Retriever(index_file, fake_vector).search("zigbee", min_score=0.5)
    assert [r["title"] for r in results] == ["Zigbee"]
    assert results[0]["source"] == "https://example.com"


def test_unrelated_query_returns_nothing(index_file):
    assert Retriever(index_file, fake_vector).search("weather", min_score=0.5) == []


def test_missing_index_returns_nothing(tmp_path):
    assert Retriever(tmp_path / "none.json", fake_vector).search("zigbee") == []


def test_split_text_overlaps():
    assert split_text("abcdefghij", size=4, overlap=1) == ["abcd", "defg", "ghij"]