"""Connects retrieval, prompts and the language model."""

from collections.abc import Iterator

from assistant.retriever import Retriever
from model.llm import chat_stream
from model.prompts import build_messages


class ChatService:
    def __init__(self, retriever: Retriever | None = None):
        self.retriever = retriever or Retriever()

    def reply(
        self,
        question: str,
        history: list[dict] | None = None,
        search_query: str | None = None,
    ) -> tuple[Iterator[str], list[dict]]:
        """Return the answer stream and the references given to the model."""
        chunks = self.retriever.search(search_query or question)
        messages = build_messages(question, chunks, history)
        sources = [{"title": c["title"], "source": c["source"]} for c in chunks]
        return chat_stream(messages), sources