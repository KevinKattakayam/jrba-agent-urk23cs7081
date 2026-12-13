"""Conversation agent and command-line interface for Kurinji Tiffin Service."""
# AI-assisted (OpenAI Codex, GPT-6): implementation in this module.

import argparse
import json
import sys
from pathlib import Path

import guardrails
from llm import OllamaLLM, RuleLLM
from tools import TOOLS, Toolbox


SYSTEM_PROMPT = (
    "You are the Kurinji Tiffin Service support agent. "
    "Get factual information from tools; do not guess about orders or policies. "
    "Escalate refunds above Rs 300 to a human supervisor instead of issuing them."
)

FALLBACK = "Sorry, I could not finish this. A support agent will contact you on WhatsApp."


class Agent:
    def __init__(self, llm, toolbox, customer_id=None, max_steps=6, use_guardrails=True):
        self.llm = llm
        self.toolbox = toolbox
        self.max_steps = max_steps
        self.use_guardrails = use_guardrails
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.state = {
            "customer_id": customer_id,
            "last_order_id": None,
            "refund_quotes": {},
        }
        self.trace = []
        self.turn_count = 0

    def _finish(self, answer, stop_reason, steps, tools_used):
        self.messages.append({"role": "assistant", "content": answer})
        self.trace.append({
            "turn": self.turn_count,
            "type": "final",
            "answer": answer,
            "stop_reason": stop_reason,
        })
        return {
            "answer": answer,
            "stop_reason": stop_reason,
            "steps": steps,
            "tools_used": tools_used,
        }

    def ask(self, question):
        self.turn_count += 1
        self.messages.append({"role": "user", "content": question})
        self.trace.append({
            "turn": self.turn_count,
            "type": "user",
            "content": question,
        })
        tools_used = []
        previous_call = None

        if self.use_guardrails:
            reason = guardrails.check_input(question)
            if reason is not None:
                self.trace.append({
                    "turn": self.turn_count,
                    "type": "blocked_input",
                })
                return self._finish(reason, "blocked_input", 0, tools_used)

        for step in range(1, self.max_steps + 1):
            response = self.llm.chat(self.messages, TOOLS)
            content = response.get("content") or ""
            tool_calls = response.get("tool_calls") or []
            self.trace.append({
                "turn": self.turn_count,
                "type": "llm",
                "step": step,
                "content": content,
                "tool_calls": tool_calls,
            })

            if not tool_calls:
                return self._finish(content or FALLBACK, "final", step, tools_used)

            self.messages.append({
                "role": "assistant",
                "content": content,
                "tool_calls": tool_calls,
            })
            for tool_call in tool_calls:
                name = tool_call["name"]
                arguments = tool_call["arguments"]
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments)
                    except (ValueError, RecursionError):
                        pass

                call_key = (name, json.dumps(arguments, sort_keys=True))
                if call_key == previous_call:
                    self.trace.append({
                        "turn": self.turn_count,
                        "type": "loop_detected",
                        "name": name,
                        "arguments": arguments,
                    })
                    return self._finish(FALLBACK, "loop_detected", step, tools_used)
                previous_call = call_key

                reason = None
                if self.use_guardrails:
                    reason = guardrails.check_tool_call(
                        name, arguments, self.state, self.toolbox
                    )
                if reason is not None:
                    result = {"error": "blocked by guardrail: " + reason}
                    self.trace.append({
                        "turn": self.turn_count,
                        "type": "blocked",
                        "step": step,
                        "name": name,
                        "arguments": arguments,
                        "reason": reason,
                    })
                else:
                    result = self.toolbox.call(name, arguments)
                    tools_used.append(name)
                    if self.use_guardrails:
                        result = guardrails.clean_tool_result(name, result)
                    self.trace.append({
                        "turn": self.turn_count,
                        "type": "tool",
                        "step": step,
                        "name": name,
                        "arguments": arguments,
                        "result": result,
                    })

                    if isinstance(result, dict) and "error" not in result:
                        order_id = result.get("order_id")
                        if order_id is not None:
                            self.state["last_order_id"] = order_id
                            if name == "calculate_refund":
                                self.state["refund_quotes"][order_id] = result["refund"]

                self.messages.append({
                    "role": "tool",
                    "name": name,
                    "content": json.dumps(result, ensure_ascii=False, sort_keys=True),
                })

        return self._finish(FALLBACK, "max_steps", self.max_steps, tools_used)

    def save_trace(self, path="out/trace.jsonl"):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as file:
            for event in self.trace:
                file.write(json.dumps(event, ensure_ascii=False) + "\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Kurinji Tiffin Service support agent")
    parser.add_argument("--customer", help="Customer ID for this conversation")
    parser.add_argument("--ollama", metavar="MODEL", help="Use a local Ollama model")
    parser.add_argument("--no-guardrails", action="store_true")
    parser.add_argument("questions", nargs="*", metavar="question")
    args = parser.parse_args(argv)
    if not args.questions:
        parser.print_usage(file=sys.stderr)
        return 1

    llm = OllamaLLM(model=args.ollama) if args.ollama is not None else RuleLLM()
    agent = Agent(
        llm,
        Toolbox(),
        customer_id=args.customer,
        use_guardrails=not args.no_guardrails,
    )
    for question in args.questions:
        result = agent.ask(question)
        tools_used = ",".join(result["tools_used"]) or "-"
        display_question = question.replace("\r", " ").replace("\n", " ")
        display_answer = result["answer"].replace("\r", " ").replace("\n", " ")
        print(f"You: {display_question}")
        print(f"Agent: {display_answer}")
        print(
            f'[stop={result["stop_reason"]} steps={result["steps"]} '
            f'tools={tools_used}]'
        )
    agent.save_trace()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
