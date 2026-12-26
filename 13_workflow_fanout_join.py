"""ADK 2.x graph: fan-out and join. Three scout nodes start from START at the same time, a JoinNode waits
for all of them, and the merge node receives one dict of their outputs keyed by node name. These scouts
are plain async functions, so no model is called at all, and there is no shared state key to race on.
"""
import asyncio
import time

from google.adk import Event, Workflow
from google.adk.runners import InMemoryRunner
from google.adk.workflow import JoinNode

from _scripted import user

T0 = 0.0


async def flights_scout():
    await asyncio.sleep(0.6)
    return Event(output={"flights": "TAP 6 seats, $310 each", "done_at_s": round(time.perf_counter() - T0, 1)})


async def hotels_scout():
    await asyncio.sleep(0.2)
    return Event(output={"hotels": "Hotel Alfama, $140/night", "done_at_s": round(time.perf_counter() - T0, 1)})


async def weather_scout():
    await asyncio.sleep(0.4)
    return Event(output={"weather": "Sunny, 24°C", "done_at_s": round(time.perf_counter() - T0, 1)})


def merge(node_input: dict):
    print("merge received keys:", sorted(node_input))
    for name in sorted(node_input, key=lambda k: node_input[k]["done_at_s"]):
        print(f"  {name:<14} done at {node_input[name]['done_at_s']}s")
    return Event(message="Plan ready: flights, hotel and weather in.")


gather = JoinNode(name="gather")
trip = Workflow(name="trip", edges=[
    ("START", flights_scout, gather),
    ("START", hotels_scout, gather),
    ("START", weather_scout, gather),
    (gather, merge),
])


async def main():
    global T0
    runner = InMemoryRunner(agent=trip, app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya")
    T0 = time.perf_counter()
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user("Plan Lisbon")):
        if e.content and e.content.parts and e.content.parts[0].text:
            print("final:", e.content.parts[0].text)
    print(f"total wall time: {time.perf_counter() - T0:.1f}s (the waits add up to 1.2s) · model calls: 0")


asyncio.run(main())
