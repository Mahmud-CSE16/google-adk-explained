"""The smallest real agent: one LlmAgent, one Python function as a tool, run by a Runner.

Watch the events: the model asks for a tool (function_call), ADK runs the Python function and
records its result (function_response), then the model answers. Every step is an Event in the session.
"""
import asyncio

from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner

from _scripted import call, model, say, show, user


def get_weather(city: str) -> dict:
    """Returns today's forecast for a city.

    Args:
        city: The city name, for example "Lisbon".
    """
    return {"city": city, "forecast": "sunny", "high_c": 24}


trip_desk = Agent(
    name="trip_desk",
    model=model(call("get_weather", city="Lisbon"),
                say("Lisbon looks great: sunny, 24°C. Pack light.")),
    description="Plans team trips.",
    instruction="You help plan team trips. Use tools for facts; never guess the weather.",
    tools=[get_weather],
)


async def main():
    runner = InMemoryRunner(agent=trip_desk, app_name="trips")
    session = await runner.session_service.create_session(app_name="trips", user_id="priya")
    async for event in runner.run_async(user_id="priya", session_id=session.id,
                                        new_message=user("What's the weather in Lisbon?")):
        print(show(event))
    s = await runner.session_service.get_session(app_name="trips", user_id="priya", session_id=session.id)
    print("events stored in the session:", len(s.events), "| authors:", [e.author for e in s.events])
    from google.adk.tools import FunctionTool
    d = FunctionTool(get_weather)._get_declaration().model_dump(exclude_none=True)
    print("schema the model sees:", {k: d[k] for k in d if k != "description"})
    print("description:", d["description"].splitlines()[0])


asyncio.run(main())
