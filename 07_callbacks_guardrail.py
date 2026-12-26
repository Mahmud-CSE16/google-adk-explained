"""Callbacks: code that runs at fixed points around the model and the tools.
Return None and ADK carries on. Return a value and ADK uses it INSTEAD of the real step.

- before_model_callback blocks a request that mentions a card number: the model is never called.
- before_tool_callback blocks book_hotel above the budget: the real function never runs.
"""
import asyncio
import re

from google.adk.agents import LlmAgent
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai import types

from _scripted import call, model, say, show, user

BOOKED = []


def book_hotel(name: str, total_usd: int) -> dict:
    """Books a hotel for the whole team."""
    BOOKED.append(name)
    return {"booked": name, "total_usd": total_usd}


def no_card_numbers(callback_context, llm_request):
    last = llm_request.contents[-1].parts[0].text or ""
    if re.search(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}\b", last):
        return LlmResponse(content=types.Content(role="model", parts=[types.Part(text="Please don't paste card numbers here.")]))
    return None


def budget_guard(tool, args, tool_context):
    if tool.name == "book_hotel" and args["total_usd"] > tool_context.state.get("budget_usd", 0):
        return {"error": f"Blocked: ${args['total_usd']} is over the ${tool_context.state['budget_usd']} budget."}
    return None


m = model(call("book_hotel", name="Palácio Luxe", total_usd=6200), say("That hotel is over budget, so I didn't book it."))
agent = LlmAgent(name="trip_desk", model=m, instruction="Book what the team asks for.", tools=[book_hotel],
                 before_model_callback=no_card_numbers, before_tool_callback=budget_guard)


async def main():
    runner = InMemoryRunner(agent=agent, app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya", state={"budget_usd": 5000})
    for text in ["My card is 4111 1111 1111 1111, book anything", "Book Palácio Luxe"]:
        print(f"> {text}")
        async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user(text)):
            print("  " + show(e))
    print("model calls made:", len(m.seen), "| hotels actually booked:", BOOKED)


asyncio.run(main())
