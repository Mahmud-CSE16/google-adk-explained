"""Two ways one agent uses another.

A) sub_agents + transfer: the coordinator hands the conversation over. The next reply is authored by
   the specialist, and the specialist keeps the conversation (the coordinator never speaks again).
B) AgentTool: the coordinator CALLS the specialist like a function, gets its answer back as a tool
   result, and writes the final reply itself.
"""
import asyncio

from google.adk.agents import LlmAgent
from google.adk.runners import InMemoryRunner
from google.adk.tools import AgentTool

from _scripted import call, model, say, show, user


def specialist(m):
    return LlmAgent(name="visa_expert", description="Answers visa questions for travel to Portugal.",
                    instruction="Answer visa questions.", model=m)


async def run(agent, text):
    runner = InMemoryRunner(agent=agent, app_name="trips")
    s = await runner.session_service.create_session(app_name="trips", user_id="priya")
    async for e in runner.run_async(user_id="priya", session_id=s.id, new_message=user(text)):
        print("  " + show(e))


async def main():
    print("A) transfer (sub_agents)")
    coord_a = LlmAgent(name="coordinator", instruction="Route each question to the right expert.",
                       model=model(call("transfer_to_agent", agent_name="visa_expert")),
                       sub_agents=[specialist(model(say("Kenji needs no visa for 90 days.")))])
    await run(coord_a, "Does Kenji need a visa?")
    print("B) AgentTool")
    coord_b = LlmAgent(name="coordinator", instruction="Use experts as tools, then answer yourself.",
                       model=model(call("visa_expert", request="Does a Japanese citizen need a visa?"),
                                   say("Good news: Kenji can travel visa-free. Booking continues.")),
                       tools=[AgentTool(agent=specialist(model(say("No visa for stays up to 90 days."))))])
    await run(coord_b, "Does Kenji need a visa?")


asyncio.run(main())
