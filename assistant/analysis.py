"""System architecture analysis."""

from assistant.chat import ChatService

TASK = """Analyse this smart home or smart building system:
{description}

Cover: architecture layers, protocols and integration, single points of failure, security risks, and improvements.
Separate facts given by the user from your assumptions."""


def analyse(service: ChatService, description: str, history: list[dict] | None = None):
    return service.reply(
        TASK.format(description=description), history, search_query=description
    )