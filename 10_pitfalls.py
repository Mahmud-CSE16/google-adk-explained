"""Three things that bite in production, measured.

1. Writing to a session object you fetched does NOT persist. State changes are saved only when they
   travel on an event (tool_context.state, callback_context.state, output_key, or an event's state_delta).
2. Two parallel agents with the same output_key: the one that finishes last silently wins.
3. A model that keeps calling tools is stopped by RunConfig(max_llm_calls=...); the default is 500.
"""
import asyncio
import time

from google.adk.agents import LlmAgent, ParallelAgent, RunConfig
from google.adk.agents.invocation_context import LlmCallsLimitExceededError
from google.adk.events import Event, EventActions
from google.adk.runners import InMemoryRunner
from google.adk.sessions import InMemorySessionService

from _scripted import call, model, say, user
import logging
logging.getLogger("google_adk").setLevel(logging.CRITICAL)   # demo 3 raises on purpose; skip the logged traceback


async def one():
    svc = InMemorySessionService()
    s = await svc.create_session(app_name="trips", user_id="priya", state={"budget_usd": 5000})
    s.state["budget_usd"] = 9000                                           # direct write: lost
    print("1) direct write  ->", (await svc.get_session(app_name="trips", user_id="priya", session_id=s.id)).state)
    await svc.append_event(s, Event(author="system", invocation_id="manual",
                                    actions=EventActions(state_delta={"budget_usd": 4500})))   # on an event: kept
    print("   via an event ->", (await svc.get_session(app_name="trips", user_id="priya", session_id=s.id)).state)


async def wait(seconds: float) -> dict:
    """Waits."""
    await asyncio.sleep(seconds)
    return {}


async def two():
    a = LlmAgent(name="cheap_scout", output_key="hotel", tools=[wait], model=model(call("wait", seconds=0.1), say("Hostel Sol, $60")))
    b = LlmAgent(name="nice_scout", output_key="hotel", tools=[wait], model=model(call("wait", seconds=0.3), say("Hotel Alfama, $140")))
    runner = InMemoryRunner(agent=ParallelAgent(name="both", sub_agents=[a, b]), app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya")
    async for _ in runner.run_async(user_id="priya", session_id=s.id, new_message=user("find a hotel")):
        pass
    s = await runner.session_service.get_session(app_name="trips", user_id="priya", session_id=s.id)
    print("2) both wrote 'hotel'; it now holds:", repr(s.state["hotel"]), "(the slower scout's answer)")


def lookup(q: str) -> dict:
    """Looks something up."""
    return {"q": q, "found": False}


async def three():
    forever = model(*[call("lookup", q=f"try {i}") for i in range(1000)])
    runner = InMemoryRunner(agent=LlmAgent(name="stubborn", tools=[lookup], model=forever), app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya")
    try:
        async for _ in runner.run_async(user_id="priya", session_id=s.id, new_message=user("find it"),
                                        run_config=RunConfig(max_llm_calls=5)):
            pass
    except LlmCallsLimitExceededError as e:
        print(f"3) stopped after {len(forever.seen)} model calls:", type(e).__name__)
    print("   default cap:", RunConfig().max_llm_calls)


async def main():
    await one(); await two(); await three()


asyncio.run(main())
