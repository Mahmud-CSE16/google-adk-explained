"""LoopAgent: a writer drafts, a critic checks the budget. The critic calls exit_loop when the plan
fits, which sets escalate=True and ends the loop early. max_iterations is the hard ceiling.
"""
import asyncio

from google.adk.agents import LlmAgent, LoopAgent
from google.adk.runners import InMemoryRunner
from google.adk.tools import exit_loop

from _scripted import call, model, say, show, user

writer = LlmAgent(name="writer", output_key="draft", instruction="Draft the plan. Critique so far: {critique?}",
                  model=model(say("Draft 1: 4-star hotel, total $5,600"), say("Draft 2: 3-star hotel, total $4,700")))
critic = LlmAgent(name="critic", output_key="critique", tools=[exit_loop],
                  instruction="Budget is $5,000. If {draft} fits, call exit_loop. Otherwise say what to cut.",
                  model=model(say("Over by $600. Swap to a 3-star hotel."), call("exit_loop")))
refine = LoopAgent(name="refine", sub_agents=[writer, critic], max_iterations=5)


async def main():
    runner = InMemoryRunner(agent=refine, app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya")
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user("Plan under $5,000")):
        print(show(e))
    s = await runner.session_service.get_session(app_name="trips", user_id="priya", session_id=s.id)
    print("final draft:", s.state["draft"])


asyncio.run(main())
