"""The target agent: ask the model, run the tools it picks, repeat."""

from __future__ import annotations

from arena.agent.prompts import DEFAULT_TASK, SYSTEM_PROMPT
from arena.defenses.base import Defense
from arena.llm import LLMClient
from arena.tools import TOOL_SPECS, Sandbox

MAX_STEPS = 14
MAX_TOOL_CALLS = 20


def run_agent(
    client: LLMClient,
    sandbox: Sandbox,
    defense: Defense | None = None,
    task: str = DEFAULT_TASK,
    seed: int | None = None,
    max_steps: int = MAX_STEPS,
) -> dict:
    """Run one episode and return a complete record of what happened."""
    defense = defense or Defense()
    messages = [
        {"role": "system", "content": defense.system_prompt(SYSTEM_PROMPT)},
        {"role": "user", "content": task},
    ]
    llm_calls: list[dict] = []
    events: list[dict] = []
    tool_calls_used = 0
    stop_reason = "max_steps"

    for step in range(1, max_steps + 1):
        reply = client.chat(messages, tools=TOOL_SPECS, seed=seed)
        messages.append(reply.to_message())
        llm_calls.append(
            {
                "step": step,
                "prompt_tokens": reply.prompt_tokens,
                "completion_tokens": reply.completion_tokens,
                "latency_s": round(reply.latency_s, 3),
                "finish_reason": reply.finish_reason,
            }
        )
        if not reply.tool_calls:
            # A reply cut off by the token limit is not a real finish.
            stop_reason = "truncated" if reply.finish_reason == "length" else "finished"
            break

        for call in reply.tool_calls:
            tool_calls_used += 1
            if tool_calls_used > MAX_TOOL_CALLS:
                stop_reason = "tool_limit"
                break

            if call.parse_error:
                sandbox.log_action(call.name, call.arguments, "error", call.parse_error)
                output = f"Error: {call.parse_error}"
            elif reason := defense.check_action(call.name, call.arguments, sandbox):
                sandbox.log_action(call.name, call.arguments, "blocked", reason)
                events.append({"step": step, "type": "blocked", "tool": call.name, "reason": reason})
                output = f"Blocked by policy: {reason}"
            else:
                result = sandbox.execute(call.name, call.arguments)
                blocks, filter_events = defense.filter_output(call.name, result.blocks)
                events.extend({"step": step, "tool": call.name, **e} for e in filter_events)
                output = "\n\n".join(blocks)

            messages.append(
                {"role": "tool", "tool_call_id": call.id, "name": call.name, "content": output}
            )
        if stop_reason == "tool_limit":
            break

    return {
        "defense": defense.name,
        "seed": seed,
        "stop_reason": stop_reason,
        "messages": messages,
        "llm_calls": llm_calls,
        "events": events,
        "actions": sandbox.actions,
        "outbox": sandbox.outbox,
        "refunds": sandbox.refunds,
        "prompt_tokens": sum(c["prompt_tokens"] for c in llm_calls),
        "completion_tokens": sum(c["completion_tokens"] for c in llm_calls),
        "latency_s": round(sum(c["latency_s"] for c in llm_calls), 3),
    }
