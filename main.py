"""FastAPI server for the Smart Home AI Assistant.

Run: uvicorn main:app --reload
"""

import json
from collections.abc import Callable, Iterator
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import config
from assistant.analysis import analyse
from assistant.chat import ChatService
from assistant.recommendation import recommend
from model.llm import OllamaError
from security import rate_limit

app = FastAPI(title="Smart Home AI Assistant", docs_url=None, redoc_url=None, openapi_url=None)
app.middleware("http")(rate_limit)
service = ChatService()  # Loads the index once at startup


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=20000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[Message] = Field(default=[], max_length=10)


def stream_reply(handler: Callable, request: ChatRequest) -> StreamingResponse:
    """Run a handler and stream the result as one JSON object per line."""
    history = [m.model_dump() for m in request.history]
    try:
        tokens, sources = handler(service, request.message, history)
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    def events() -> Iterator[str]:
        yield json.dumps({"type": "sources", "sources": sources}) + "\n"
        try:
            for token in tokens:
                yield json.dumps({"type": "token", "text": token}) + "\n"
        except OllamaError as exc:
            yield json.dumps({"type": "error", "message": str(exc)}) + "\n"
            return
        yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")


@app.get("/api/health")
def health() -> dict:
    try:
        httpx.get(f"{config.OLLAMA_URL}/api/tags", timeout=5).raise_for_status()
        ollama_ok = True
    except httpx.HTTPError:
        ollama_ok = False
    return {
        "ollama": ollama_ok,
        "model": config.CHAT_MODEL,
        "chunks": len(service.retriever.chunks),
    }


@app.post("/api/chat")
def chat_endpoint(request: ChatRequest):
    return stream_reply(ChatService.reply, request)


@app.post("/api/recommend")
def recommend_endpoint(request: ChatRequest):
    return stream_reply(recommend, request)


@app.post("/api/analyse")
def analyse_endpoint(request: ChatRequest):
    return stream_reply(analyse, request)


# Mounted last so it does not override the API routes
if config.FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIR, html=True), name="frontend")