# Google ADK Explained: the code

The 16 runnable demos behind the Hexcursion Studio video **Google ADK Explained: Agents, State, Workflows and Guardrails (ADK 2)**.

[![Watch the video: Google ADK Explained](https://img.youtube.com/vi/-rdLlnd9co8/maxresdefault.jpg)](https://www.youtube.com/watch?v=-rdLlnd9co8)

**▶ [Watch the video on YouTube](https://www.youtube.com/watch?v=-rdLlnd9co8)** · **📖 [Read the written version](https://hexcursion.com/blog/google-adk-explained)**

The demos follow one story: an agent team planning an offsite in Lisbon for six people, under $5,000. They start with a single agent and end with the whole trip desk as one graph.

## Run it

You need Python 3.12. You don't need an API key.

```bash
git clone https://github.com/Mahmud-CSE16/google-adk-explained.git
cd google-adk-explained
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python 01_first_agent.py
```

To run every demo and rewrite [`OUTPUT.md`](OUTPUT.md), install [uv](https://docs.astral.sh/uv/) and run `python3 run_all.py`.

## The demos

| File | What it shows |
|---|---|
| [`01_first_agent.py`](01_first_agent.py) | The smallest real agent: one agent, one tool, one Runner |
| [`02_state_scopes.py`](02_state_scopes.py) | State scopes, and what survives a new session or a different user |
| [`03_sequential_output_key.py`](03_sequential_output_key.py) | Passing data between agents with `output_key` and `{key}` |
| [`04_parallel_fanout.py`](04_parallel_fanout.py) | Three scouts working at the same time |
| [`05_loop_critic.py`](05_loop_critic.py) | A writer and a critic looping until the plan fits the budget |
| [`06_transfer_vs_agenttool.py`](06_transfer_vs_agenttool.py) | Handing over a conversation, or calling an agent like a function |
| [`07_callbacks_guardrail.py`](07_callbacks_guardrail.py) | Callbacks that block a bad request or an over-budget booking |
| [`08_memory_artifacts.py`](08_memory_artifacts.py) | Long-term memory and versioned files |
| [`09_confirmation_hitl.py`](09_confirmation_hitl.py) | Human in the loop: nothing is paid until a person approves |
| [`10_pitfalls.py`](10_pitfalls.py) | Three mistakes that bite in production, measured |
| [`11_graph_workflow.py`](11_graph_workflow.py) | ADK 2 graph: routing |
| [`12_persistence.py`](12_persistence.py) | Sessions that survive a restart |
| [`13_workflow_fanout_join.py`](13_workflow_fanout_join.py) | ADK 2 graph: fan-out and join |
| [`14_workflow_loop.py`](14_workflow_loop.py) | ADK 2 graph: a loop with a hard limit |
| [`15_trip_desk_graph.py`](15_trip_desk_graph.py) | The whole trip desk as one graph |
| [`16_deprecations.py`](16_deprecations.py) | The ADK 1 workflow agents that now print deprecation warnings |

Demos 03, 04, 05 and part of 10 use the ADK 1 style workflow agents, which are deprecated in ADK 2. For new projects, start from 11, 13, 14 and 15.

## Where is Gemini?

[`_scripted.py`](_scripted.py) stands in for the model, so every run is repeatable and free. It is a real ADK `BaseLlm` class that replays scripted turns. The Runner, events, sessions, state, tools, callbacks and workflows are all real ADK.

To use Gemini instead, set `GOOGLE_API_KEY` and replace `model=model(...)` in a demo with a Gemini model name, such as `model="gemini-flash-latest"`. The answers will then vary from run to run.

## Versions

Tested on google-adk 2.11.0 and Python 3.12. ADK moves quickly, so newer versions may behave differently.

## License

[MIT](LICENSE). Use the code however you like, and keep the copyright notice.

---

Made by [Hexcursion Studio](https://hexcursion.com). Questions are welcome in the [video comments](https://www.youtube.com/watch?v=-rdLlnd9co8).
