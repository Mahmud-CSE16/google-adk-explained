"""ADK 2.x graph: a loop is a back-edge. The writer (an agent) drafts, the budget check (a plain function)
routes REVISE back to the writer or DONE forward. A graph cycle is not bounded automatically, so the
check also stops after MAX_ROUNDS.
"""
import asyncio
import re

from google.adk import Agent, Event, Workflow
from google.adk.runners import InMemoryRunner

from _scripted import model, say, user

BUDGET, MAX_ROUNDS = 5000, 5
rounds = []

writer = Agent(name="writer", instruction="Draft the trip plan with a total in dollars.",
               model=model(say("Draft 1: 4-star hotel, total $5,600"), say("Draft 2: 3-star hotel, total $4,700")))


def budget_check(node_input: str):
    total = int(re.search(r"\$([\d,]+)", node_input).group(1).replace(",", ""))
    rounds.append(total)
    if total <= BUDGET or len(rounds) >= MAX_ROUNDS:
        return Event(route="DONE", output=node_input)
    return Event(route="REVISE", output=f"Over by ${total - BUDGET}. Cut costs.")


def finish(node_input: str):
    return Event(message=f"Approved: {node_input}")


trip = Workflow(name="refine", edges=[
    ("START", writer, budget_check),
    (budget_check, {"REVISE": writer, "DONE": finish}),
])


async def main():
    runner = InMemoryRunner(agent=trip, app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya")
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user("Plan under $5,000")):
        text = e.content.parts[0].text if e.content and e.content.parts and e.content.parts[0].text else None
        if text or e.actions.route:
            print(f"{e.node_info.path or e.author:<26} {'route=' + repr(e.actions.route) + ' ' if e.actions.route else ''}{text or ''}")
    print("totals checked:", rounds)


asyncio.run(main())
