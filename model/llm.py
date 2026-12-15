"""Chat client for the local Qwen model served by Ollama."""

import json
from collections.abc import Iterator

import httpx

import config


class OllamaError(RuntimeError):
    """Raised when Ollama cannot complete a request."""


def chat_stream(messages: list[dict]) -> Iterator[str]:
    """Yield the answer from Qwen piece by piece."""
    payload = {
        "model": config.CHAT_MODEL,
        "messages": messages,
        "stream": True,
        "think": config.THINK,
        "options": {
            "temperature": config.TEMPERATURE,
            "num_ctx": config.NUM_CTX,
        },
    }

    try:
        with httpx.stream(
            "POST",
            f"{config.OLLAMA_URL}/api/chat",
            json=payload,
            timeout=config.REQUEST_TIMEOUT,
        ) as response:
            if response.status_code != 200:
                response.read()
                raise OllamaError(f"Ollama error {response.status_code}: {response.text}")

            for line in response.iter_lines():
                if not line:
                    continue
                data = json.loads(line)
                if "error" in data:
                    raise OllamaError(data["error"])
                # Only the final answer is returned, not the thinking trace
                content = data.get("message", {}).get("content", "")
                if content:
                    yield content
    except httpx.HTTPError as exc:
        raise OllamaError(f"Cannot reach Ollama at {config.OLLAMA_URL}: {exc}") from exc


def chat(messages: list[dict]) -> str:
    """Return the full answer as one string."""
    return "".join(chat_stream(messages))