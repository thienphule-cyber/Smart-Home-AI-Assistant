"""Central configuration for the Smart Home AI Assistant."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Project paths
BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
DOCUMENTS_DIR = KNOWLEDGE_DIR / "documents"
DATA_DIR = BASE_DIR / "data"
FRONTEND_DIR = BASE_DIR / "frontend"
INDEX_FILE = DATA_DIR / "index.json"

# Load optional overrides from .env
load_dotenv(BASE_DIR / ".env")

# Ollama
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
CHAT_MODEL = os.getenv("CHAT_MODEL", "qwen3.5:4b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "qwen3-embedding:0.6b")
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "300"))

# Generation
THINK = os.getenv("THINK", "false").lower() == "true"  # False gives faster replies
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.4"))
NUM_CTX = int(os.getenv("NUM_CTX", "8192"))  # Context window in tokens
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "10"))  # Messages kept per chat

# Retrieval (RAG)
TOP_K = int(os.getenv("TOP_K", "4"))  # Chunks added to the prompt
MIN_SCORE = float(os.getenv("MIN_SCORE", "0.45"))  # Minimum cosine similarity
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))  # Characters per chunk
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "100"))