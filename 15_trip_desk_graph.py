"""The whole trip desk as one ADK 2.x graph, end to end.

    classify (agent) -> router -> PLAN:     plan_trip (a nested Workflow)
                               -> QUESTION: visa_expert (agent)
    plan_trip: 3 scouts in parallel -> join -> writer (agent) -> budget_check -> REVISE back to writer
                                                                           -> DONE -> approve (waits for Priya) -> book

The approval node pauses the whole run with RequestInput. Priya's reply comes back as a function response,
the run resumes from there, and only then does book() run. Three model calls in total.
"""
import asyncio
import re

from google.adk import Agent, Event, Workflow
from google.adk.events import RequestInput
from google.adk.runners import InMemoryRunner
from google.adk.workflow import JoinNode
from google.genai import types

from _scripted import model, say, user

BOOKED = []
classify_model = model(say("PLAN"))
writer_model = model(say("Draft 1: 4-star hotel, total $5,600"), say("Draft 2: 3-star hotel, total $4,700"))

classify = Agent(name="classify", model=classify_model, instruction='Label the request "PLAN" or "QUESTION".')
visa_expert = Agent(name="visa_expert", model=model(say("No visa needed for 90 days.")), instruction="Answer visa questions.")
writer = Agent(name="writer", model=writer_model, instruction="Draft the plan with a total in dollars.")


async def flights_scout():
    await asyncio.sleep(0.3); return Event(output="TAP 6 seats, $310 each")


async def hotels_scout():
    await asyncio.sleep(0.1); return Event(output="Hotel Alfama, $140/night")


async def weather_scout():
    await asyncio.sleep(0.2); return Event(output="Sunny, 24°C")


def router(node_input: str):
    return Event(route=node_input.strip())


def budget_check(node_input: str):
    total = int(re.search(r"\$([\d,]+)", node_input).group(1).replace(",", ""))
    if total <= 5000:
        return Event(route="DONE", output=node_input)
    return Event(route="REVISE", output=f"Over by ${total - 5000}. Cut costs.")


def approve(node_input: str):
    yield RequestInput(message=f"{node_input}. Approve the $840 hotel deposit?")


def book(node_input):
    BOOKED.append(840)
    return Event(message=f"Booked. Priya said: {node_input}")


gather = JoinNode(name="gather")
plan_trip = Workflow(name="plan_trip", edges=[
    ("START", flights_scout, gather), ("START", hotels_scout, gather), ("START", weather_scout, gather),
    (gather, writer, budget_check),
    (budget_check, {"REVISE": writer, "DONE": approve}),
    (approve, book),
])
trip_desk = Workflow(name="trip_desk", edges=[
    ("START", classify, router),
    (router, {"PLAN": plan_trip, "QUESTION": visa_expert}),
])


def line(e):
    parts = e.content.parts if e.content and e.content.parts else []
    for p in parts:
        if p.function_call and p.function_call.name == "adk_request_input":
            return f"{e.node_info.path:<44} PAUSED: {p.function_call.args['message']}", p.function_call
        if p.text:
            return f"{e.node_info.path:<44} {p.text}", None
    if e.actions.route:
        return f"{e.node_info.path:<44} route={e.actions.route!r}", None
    return None, None


async def main():
    runner = InMemoryRunner(agent=trip_desk, app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya")
    ask = None
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user("Plan our offsite in Lisbon, 6 people, under $5,000")):
        text, fc = line(e)
        ask = fc or ask
        if text:
            print(text)
    print(f"-- run paused. booked so far: {BOOKED}. Priya taps Approve --")
    reply = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
        id=ask.id, name=ask.name, response={"result": "Approve"}))])
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=reply):
        text, _ = line(e)
        if text:
            print(text)
    print(f"booked: {BOOKED} | model calls: {len(classify_model.seen) + len(writer_model.seen)}")


asyncio.run(main())
