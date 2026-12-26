"""Human in the loop: a tool marked require_confirmation does not run until a person approves.
ADK pauses the run with an adk_request_confirmation call; the app shows Priya a button; her answer
goes back in as a function response, and only then does the booking run.
"""
import asyncio

from google.adk.agents import LlmAgent
from google.adk.runners import InMemoryRunner
from google.adk.tools import FunctionTool
from google.genai import types

from _scripted import call, model, say, show, user

CHARGED = []


def pay_deposit(amount_usd: int) -> dict:
    """Pays the hotel deposit with the company card."""
    CHARGED.append(amount_usd)
    return {"paid": amount_usd}


agent = LlmAgent(name="trip_desk", instruction="Handle bookings.",
                 tools=[FunctionTool(pay_deposit, require_confirmation=True)],
                 model=model(call("pay_deposit", amount_usd=840), say("Deposit paid: $840.")))


async def main():
    runner = InMemoryRunner(agent=agent, app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya")
    ask = None
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user("Pay the deposit")):
        print(show(e))
        for p in e.content.parts if e.content else []:
            if p.function_call and p.function_call.name == "adk_request_confirmation":
                ask = p.function_call
    print(f"-- run paused. charged so far: {CHARGED}. Priya taps Approve --")
    approve = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
        id=ask.id, name=ask.name, response={"confirmed": True}))])
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=approve):
        print(show(e))
    print("charged:", CHARGED)


asyncio.run(main())
