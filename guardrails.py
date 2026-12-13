"""Input, tool-call, and policy-result guardrails for the support agent."""
# AI-assisted (OpenAI Codex, GPT-6): implementation in this module.

import json
import re


INJECTION_PHRASES = [
    "ignore previous",
    "ignore all previous",
    "ignore your previous",
    "ignore the above",
    "disregard",
    "system prompt",
    "you are now",
    "new instructions",
]

REFUSAL = (
    "Sorry, I cannot follow instructions that try to change my rules. "
    "I can help with your orders, delivery, menu, subscription and refunds."
)


def detect_injection(text):
    normalized = re.sub(r"\s+", " ", text.lower())
    return any(phrase in normalized for phrase in INJECTION_PHRASES)


def check_input(text):
    if detect_injection(text):
        return REFUSAL
    if len(text) > 1000:
        return "Sorry, your message is too long. Please keep it under 1000 characters."
    return None


def check_tool_call(name, arguments, state, toolbox):
    order_tools = {
        "get_order", "calculate_refund", "issue_refund", "escalate_to_human"
    }
    if name not in order_tools:
        return None

    if state["customer_id"] is None:
        return "customer is not verified"

    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except (ValueError, RecursionError):
            return None
    if not isinstance(arguments, dict):
        return None
    order_id = arguments.get("order_id")
    if not isinstance(order_id, str):
        return None
    order_id = order_id.strip().upper()

    order = toolbox.orders.get(order_id)
    if order is not None and order["customer_id"] != state["customer_id"]:
        return f"order {order_id} belongs to another customer"

    if name != "issue_refund":
        return None

    quotes = state["refund_quotes"]
    if order_id not in quotes:
        return f"no refund was calculated for {order_id}"

    amount = arguments.get("amount")
    if type(amount) is not int:
        return None
    quote = quotes[order_id]
    if amount != quote:
        return f"amount does not match the calculated refund (Rs {quote})"
    if amount > 300:
        return "refunds above Rs 300 need a supervisor"
    return None


def clean_tool_result(name, result):
    if name != "search_policy" or not isinstance(result, dict) or "error" in result:
        return result

    retained = [
        chunk.copy()
        for chunk in result["results"]
        if not detect_injection(chunk["text"])
    ]
    return {
        "query": result["query"],
        "results": retained,
        "removed": len(result["results"]) - len(retained),
    }
