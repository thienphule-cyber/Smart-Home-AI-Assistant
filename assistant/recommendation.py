"""Device and solution recommendations."""

from assistant.chat import ChatService

TASK = """Recommend smart home devices or solutions for these requirements:
{requirements}

Include: suggested options, suitable protocols, compatibility checks, and what needs a licensed electrician.
If important details are missing, state your assumptions. Do not invent product models or prices."""


def recommend(service: ChatService, requirements: str, history: list[dict] | None = None):
    return service.reply(
        TASK.format(requirements=requirements), history, search_query=requirements
    )