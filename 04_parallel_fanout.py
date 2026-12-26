"""ParallelAgent: three scouts run at the same time, each on its own branch, each writing its own
state key. A SequentialAgent then runs a merger that reads all three. Each scout's tool waits a
different time, so the finish order shows they really overlap.
"""
import asyncio
import time

from google.adk.agents import LlmAgent, ParallelAgent, SequentialAgent
from google.adk.runners import InMemoryRunner

from _scripted import call, model, say, show, user

T0 = 0.0


async def search(kind: str, seconds: float) -> dict:
    """Searches flights, hotels or weather."""
    await asyncio.sleep(seconds)
    return {"kind": kind, "done_at_s": round(time.perf_counter() - T0, 1)}


def scout(name, kind, secs, answer):
    return LlmAgent(name=name, model=model(call("search", kind=kind, seconds=secs), say(answer)),
                    instruction=f"Find {kind}.", tools=[search], output_key=kind)


fan_out = ParallelAgent(name="fan_out", sub_agents=[
    scout("flights_scout", "flights", 0.6, "TAP 6 seats, $310 each"),
    scout("hotels_scout", "hotels", 0.2, "Hotel Alfama, $140/night"),
    scout("weather_scout", "weather", 0.4, "Sunny, 24°C")])
merger = LlmAgent(name="merger", model=model(say("Plan ready: flights, hotel and weather in.")),
                  instruction="Merge: {flights} | {hotels} | {weather}")
trip = SequentialAgent(name="trip", sub_agents=[fan_out, merger])


async def main():
    global T0
    T0 = time.perf_counter()
    runner = InMemoryRunner(agent=trip, app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya")
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user("Plan Lisbon")):
        print(show(e))
    print(f"total wall time: {time.perf_counter() - T0:.1f}s (the waits add up to 1.2s)")


asyncio.run(main())
