"""State has four scopes, chosen by a key prefix. A tool writes one key of each kind, then we open
a NEW session for the same user, and a session for a different user, and see what survived.

    no prefix   this session only
    user:       every session of this user
    app:        every user of this app
    temp:       this invocation only, never saved
"""
import asyncio

from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import ToolContext

from _scripted import call, model, say, show, user


def remember_trip(city: str, tool_context: ToolContext) -> dict:
    """Saves the trip details for this team."""
    tool_context.state["city"] = city                         # session scope
    tool_context.state["user:diet"] = "vegetarian"            # follows Priya to every session
    tool_context.state["app:currency"] = "EUR"                # shared by every user of the app
    tool_context.state["temp:raw_quote"] = "<4 KB of JSON>"   # scratch for this invocation only
    return {"saved": True}


agent = Agent(name="trip_desk", model=model(call("remember_trip", city="Lisbon"), say("Saved.")),
              instruction="Plan trips.", tools=[remember_trip])


async def main():
    svc = InMemorySessionService()
    runner = Runner(agent=agent, app_name="trips", session_service=svc)
    s1 = await svc.create_session(app_name="trips", user_id="priya")
    async for e in runner.run_async(user_id="priya", session_id=s1.id, new_message=user("Lisbon, please")):
        print(show(e))
    s1 = await svc.get_session(app_name="trips", user_id="priya", session_id=s1.id)
    s2 = await svc.create_session(app_name="trips", user_id="priya")
    s3 = await svc.create_session(app_name="trips", user_id="kenji")
    print("priya, same session :", dict(s1.state))
    print("priya, new session  :", dict(s2.state))
    print("kenji, new session  :", dict(s3.state))


asyncio.run(main())
