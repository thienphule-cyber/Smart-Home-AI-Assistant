"""Build data/index.json from the knowledge folder.

Run from the project root: python -m scripts.build_index
"""

import json
import sys
from pathlib import Path

# Allow running this file directly as well as with -m
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from assistant.retriever import build_index
from model.llm import OllamaError


def main() -> int:
    print(f"Embedding model: {config.EMBED_MODEL}")
    print(f"Knowledge folder: {config.KNOWLEDGE_DIR}")

    try:
        count = build_index()
    except json.JSONDecodeError as exc:
        print(f"Invalid JSON in a knowledge file: {exc}")
        return 1
    except KeyError as exc:
        print(f"A knowledge entry is missing the field {exc}")
        return 1
    except OllamaError as exc:
        print(f"{exc}\nCheck that Ollama is running and the model is pulled.")
        return 1

    if count == 0:
        print("No knowledge found. Check the knowledge folder.")
        return 1

    print(f"Indexed {count} chunks into {config.INDEX_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())