# Smart Home AI Assistant

A local, privacy-friendly AI assistant for smart home questions. It runs entirely on your own machine using [Ollama](https://ollama.com) with Qwen models, and uses Retrieval-Augmented Generation (RAG) to answer from your own knowledge documents.

## Features

- Chat assistant with a simple web frontend
- Fully local: no cloud API and no data leaves your computer
- RAG over documents in `knowledge/documents/`
- Configurable through environment variables
- Basic per-IP rate limiting for the API

## Project Structure

```
assistant/   Core assistant logic (chat, retrieval)
frontend/    Web user interface
knowledge/   Knowledge base documents
model/       Model related files
scripts/     Helper scripts (e.g. building the search index)
tests/       Tests
config.py    Central configuration
security.py  Rate limiting middleware
main.py      FastAPI application entry point
```

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com/download) installed and running
- About 4 GB of free RAM for the default models

## Installation

```bash
git clone https://github.com/thienphule-cyber/Smart-Home-AI-Assistant.git
cd Smart-Home-AI-Assistant

python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate

pip install -r requirements.txt
```

Pull the default models:

```bash
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
```

## Build the Knowledge Index

Put your documents in `knowledge/documents/`, then build the index:

```bash
python scripts/<your_index_script>.py
```

This creates `data/index.json`.

## Run

```bash
uvicorn main:app --reload
```

Open http://localhost:8000 in your browser.

## Configuration

Optional settings can be placed in a `.env` file in the project root:

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_URL` | `http://localhost:11434` | Ollama server address |
| `CHAT_MODEL` | `qwen3.5:4b` | Chat model |
| `EMBED_MODEL` | `qwen3-embedding:0.6b` | Embedding model |
| `REQUEST_TIMEOUT` | `300` | Request timeout (seconds) |
| `THINK` | `false` | Enable model reasoning (slower) |
| `TEMPERATURE` | `0.4` | Sampling temperature |
| `NUM_CTX` | `8192` | Context window (tokens) |
| `MAX_HISTORY` | `10` | Messages kept per chat |
| `TOP_K` | `4` | Chunks added to the prompt |
| `MIN_SCORE` | `0.45` | Minimum cosine similarity |
| `CHUNK_SIZE` | `800` | Characters per chunk |
| `CHUNK_OVERLAP` | `100` | Chunk overlap |
| `RATE_LIMIT` | `10` | Max POST requests per IP per minute |

## Tests

```bash
pytest tests/
```

## Limitations

- Answer quality depends on the small local model and on the knowledge documents provided.
- The assistant gives general information only and must not be relied on for electrical, gas, or safety-critical work. Consult a qualified professional.

## License

Released under the MIT License. See [LICENSE.md](LICENSE.md).

## References

See [references.md](references.md).