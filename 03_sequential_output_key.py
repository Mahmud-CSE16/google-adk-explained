"""Data flow between agents: output_key writes an agent's final answer into state, and {key} in the
next agent's instruction reads it. A SequentialAgent runs them in order. No model decides the order.
The scripted model records the instruction ADK actually sent, so we can see the template filled in.
"""
import asyncio

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.runners import InMemoryRunner

from _scripted import model, say, show, user

scout_model = model(say("Hotel Alfama, $140/night, 0.4 km from venue"))
writer_model = model(say("Day 1: check in at Hotel Alfama ($140/night). Walk 5 min to the venue."))

scout = LlmAgent(name="scout", model=scout_model, instruction="Find one hotel near the venue.",
                 output_key="hotel")
writer = LlmAgent(name="writer", model=writer_model,
                  instruction="Write day 1 of the itinerary. Hotel: {hotel}. Diet: {user:diet?}")
pipeline = SequentialAgent(name="plan_pipeline", sub_agents=[scout, writer])


async def main():
    runner = InMemoryRunner(agent=pipeline, app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya", state={"user:diet": "vegetarian"})
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user("Plan day 1")):
        print(show(e))
    s = await runner.session_service.get_session(app_name="trips", user_id="priya", session_id=s.id)
    print("state after:", dict(s.state))
    si = writer_model.seen[0][0]
    print("writer's instruction as sent:", si[si.index("Write day 1"):].splitlines()[0])


asyncio.run(main())
