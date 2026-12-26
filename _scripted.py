"""A scripted stand-in for Gemini, so every demo runs offline with no API key.

ScriptedLlm is a real ADK model class (google.adk.models.BaseLlm). Each call to the model pops the next
scripted turn: text, a function call, or several function calls. Everything else in these demos (the
Runner, events, sessions, state, tools, callbacks, workflow agents) is real google-adk.
It also records what ADK sent it (the system instruction and the conversation), so a demo can show
exactly what the model would have seen.
"""
from __future__ import annotations

import asyncio
import logging
import warnings
from typing import Any, AsyncGenerator

from google.adk.models import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

warnings.filterwarnings("ignore")
logging.getLogger("google_adk").setLevel(logging.ERROR)   # hides "missing token usage" notes: a scripted model has none


def say(text: str) -> list[types.Part]:
    return [types.Part(text=text)]


def call(name: str, /, **args: Any) -> list[types.Part]:
    return [types.Part(function_call=types.FunctionCall(name=name, args=args))]


def calls(*pairs: tuple[str, dict]) -> list[types.Part]:
    return [types.Part(function_call=types.FunctionCall(name=n, args=a)) for n, a in pairs]


class ScriptedLlm(BaseLlm):
    model: str = "scripted"
    turns: list = []
    seen: list = []          # (system_instruction, [roles of contents]) per call

    async def generate_content_async(self, llm_request: LlmRequest, stream: bool = False) -> AsyncGenerator[LlmResponse, None]:
        si = llm_request.config.system_instruction if llm_request.config else None
        self.seen.append((si if isinstance(si, str) else str(si), [c.role for c in llm_request.contents]))
        parts = self.turns.pop(0) if self.turns else say("(script ended)")
        await asyncio.sleep(0)
        yield LlmResponse(content=types.Content(role="model", parts=parts))


def model(*turns) -> ScriptedLlm:
    return ScriptedLlm(turns=list(turns), seen=[])


def show(event) -> str:
    """One line per event: author, what it carries, and its state_delta."""
    bits = []
    for p in (event.content.parts if event.content and event.content.parts else []):
        if p.function_call:
            bits.append(f"call {p.function_call.name}({', '.join(f'{k}={v!r}' for k, v in (p.function_call.args or {}).items())})")
        elif p.function_response:
            bits.append(f"result {p.function_response.name} -> {p.function_response.response}")
        elif p.text:
            bits.append(f"text {p.text!r}")
    a = event.actions
    if a.state_delta:
        bits.append(f"state_delta={dict(a.state_delta)}")
    if a.artifact_delta:
        bits.append(f"artifact_delta={dict(a.artifact_delta)}")
    if a.transfer_to_agent:
        bits.append(f"transfer_to_agent={a.transfer_to_agent!r}")
    if a.escalate:
        bits.append("escalate=True")
    br = f" [{event.branch}]" if event.branch else ""
    return f"{event.author:<12}{br} {' | '.join(bits) or '(no content)'}"


def user(text: str) -> types.Content:
    return types.Content(role="user", parts=[types.Part(text=text)])
