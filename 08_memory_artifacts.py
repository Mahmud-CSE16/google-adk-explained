"""Memory and artifacts.

Memory is long-term and searchable across sessions: after a trip, the session is added to the
MemoryService, and a month later a NEW session finds "vegetarian" with a search.
Artifacts are files (bytes + mime type), saved under a name, with a new version on every save.
"""
import asyncio

from google.adk.agents import LlmAgent
from google.adk.artifacts import InMemoryArtifactService
from google.adk.memory import InMemoryMemoryService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import ToolContext
from google.genai import types

from _scripted import call, model, say, show, user


async def save_itinerary(text: str, tool_context: ToolContext) -> dict:
    """Saves the itinerary as a file."""
    v = await tool_context.save_artifact("itinerary.md", types.Part.from_bytes(data=text.encode(), mime_type="text/markdown"))
    return {"saved_version": v}


agent = LlmAgent(name="trip_desk", instruction="Plan trips.", tools=[save_itinerary],
                 model=model(say("Noted: the whole team eats vegetarian."),
                             call("save_itinerary", text="# Lisbon v1"), say("Saved."),
                             call("save_itinerary", text="# Lisbon v2, 3-star hotel"), say("Updated.")))


async def main():
    sessions, memory, files = InMemorySessionService(), InMemoryMemoryService(), InMemoryArtifactService()
    runner = Runner(agent=agent, app_name="trips", session_service=sessions, memory_service=memory, artifact_service=files)
    s = await sessions.create_session(app_name="trips", user_id="priya")
    for text in ["We're all vegetarian.", "Save the itinerary", "Save it again with the cheaper hotel"]:
        async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user(text)):
            print(show(e))
    print("versions of itinerary.md:", await files.list_versions(app_name="trips", user_id="priya", session_id=s.id, filename="itinerary.md"))
    latest = await files.load_artifact(app_name="trips", user_id="priya", session_id=s.id, filename="itinerary.md")
    print("latest:", latest.inline_data.data.decode())
    await memory.add_session_to_memory(await sessions.get_session(app_name="trips", user_id="priya", session_id=s.id))
    hits = await memory.search_memory(app_name="trips", user_id="priya", query="vegetarian")
    print("a month later, search 'vegetarian':", [m.content.parts[0].text for m in hits.memories])


asyncio.run(main())
