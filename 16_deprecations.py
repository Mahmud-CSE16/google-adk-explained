"""ADK 2.x still ships the 1.x workflow agents, but each one warns on construction. Real messages."""
import warnings

from google.adk.agents import LlmAgent, LoopAgent, ParallelAgent, SequentialAgent

for cls in (SequentialAgent, ParallelAgent, LoopAgent):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        cls(name="x", sub_agents=[LlmAgent(name="a", model="gemini-flash-latest")])
    msgs = [str(m.message) for m in w if issubclass(m.category, DeprecationWarning) and cls.__name__ in str(m.message)]
    print(f"{cls.__name__:<16} {msgs[0] if msgs else '(no warning)'}")
