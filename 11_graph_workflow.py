"""ADK 2.x graph workflow: nodes and edges you draw yourself. An agent classifies the request, a plain
Python function routes on the answer, and only the matching branch runs. Function nodes call no model,
and each node's return value is the next node's input.
"""
import asyncio

from google.adk import Agent, Event, Workflow
from google.adk.runners import InMemoryRunner

from _scripted import model, say, user

classify = Agent(name="classify", model=model(say("CHANGE")),
                 instruction='Classify the request as "NEW_TRIP", "CHANGE" or "CANCEL". Reply with the label only.')


def router(node_input: str):
    return Event(route=node_input.strip())


def new_trip():
    return Event(message="Starting a new trip plan...")


def change_booking():
    return Event(message="Opening the existing booking to change dates...")


def cancel():
    return Event(message="Cancelling and checking the refund policy...")


root = Workflow(name="trip_router", edges=[
    ("START", classify, router),
    (router, {"NEW_TRIP": new_trip, "CHANGE": change_booking, "CANCEL": cancel}),
])


async def main():
    runner = InMemoryRunner(agent=root, app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya")
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user("Move our Lisbon trip a week later")):
        text = e.content.parts[0].text if e.content and e.content.parts and e.content.parts[0].text else None
        route = e.actions.route
        if text or route:
            print(f"{e.node_info.path or e.author:<30} {'route=' + repr(route) if route else ''}{text or ''}")


asyncio.run(main())
