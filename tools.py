"""Function schemas and data-backed tools for Kurinji Tiffin Service."""
# AI-assisted (OpenAI Codex, GPT-6): implementation in this module.

import csv
import json
import re
from datetime import datetime
from pathlib import Path

from rag import PolicySearch


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order",
            "description": "Look up an order and its delivery details.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID, such as KTS1004.",
                    },
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_pincode",
            "description": "Check whether a pincode is served and find its delivery fee.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pincode": {
                        "type": "string",
                        "description": "The six-digit delivery pincode.",
                    },
                },
                "required": ["pincode"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_policy",
            "description": "Search the policy documents for a question.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The question to search for in policy documents.",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_refund",
            "description": "Calculate a refund for a delivered order and reason.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID to calculate a refund for.",
                    },
                    "reason": {
                        "type": "string",
                        "description": "The reason for the requested refund.",
                        "enum": ["late", "quality", "wrong_item"],
                    },
                },
                "required": ["order_id", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "issue_refund",
            "description": "Issue an approved refund for an order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID to refund.",
                    },
                    "amount": {
                        "type": "integer",
                        "description": "The refund amount in rupees.",
                    },
                },
                "required": ["order_id", "amount"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Send an order issue to a human supervisor.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID needing human attention.",
                    },
                    "summary": {
                        "type": "string",
                        "description": "A short summary of the issue.",
                    },
                },
                "required": ["order_id", "summary"],
            },
        },
    },
]


class Toolbox:
    def __init__(self, data_dir="data", docs_dir="docs"):
        data_path = Path(data_dir)
        with (data_path / "orders.csv").open(newline="", encoding="utf-8") as file:
            self.orders = {row["order_id"]: row for row in csv.DictReader(file)}
        with (data_path / "zones.csv").open(newline="", encoding="utf-8") as file:
            self.zones = {row["pincode"]: row for row in csv.DictReader(file)}
        self.search = PolicySearch(docs_dir)
        self.refunds = []
        self.escalations = []

    def get_order(self, order_id):
        order_id = order_id.strip().upper()
        row = self.orders.get(order_id)
        if row is None:
            return {"error": f"order {order_id} not found"}

        delivered_time = row["delivered_time"] or None
        late_minutes = None
        if row["status"] == "Delivered" and delivered_time is not None:
            promised = datetime.strptime(row["promised_time"], "%H:%M")
            delivered = datetime.strptime(delivered_time, "%H:%M")
            late_minutes = int((delivered - promised).total_seconds() / 60)

        return {
            "order_id": row["order_id"],
            "customer_id": row["customer_id"],
            "items": row["items"],
            "payment": row["payment"],
            "status": row["status"],
            "promised_time": row["promised_time"],
            "amount": int(row["amount"]),
            "delivered_time": delivered_time,
            "late_minutes": late_minutes,
        }

    def check_pincode(self, pincode):
        if re.fullmatch(r"[0-9]{6}", pincode) is None:
            return {"error": "pincode must have 6 digits"}

        row = self.zones.get(pincode)
        if row is None:
            return {
                "pincode": pincode,
                "area": None,
                "serviceable": False,
                "delivery_fee": None,
            }

        serviceable = row["serviceable"] == "Yes"
        return {
            "pincode": pincode,
            "area": row["area"],
            "serviceable": serviceable,
            "delivery_fee": int(row["delivery_fee"]) if serviceable else None,
        }

    def search_policy(self, query):
        return {"query": query, "results": self.search.search(query, k=3)}

    def calculate_refund(self, order_id, reason):
        order = self.get_order(order_id)
        if "error" in order:
            return order
        if order["status"] != "Delivered":
            return {
                "error": (
                    f'order {order["order_id"]} is {order["status"]}; '
                    "only delivered orders can be refunded"
                )
            }

        if reason == "late":
            minutes = order["late_minutes"]
            percent = 50 if minutes >= 60 else 25 if minutes >= 30 else 0
        else:
            percent = {"quality": 50, "wrong_item": 100}[reason]

        refund = (order["amount"] * percent + 50) // 100
        return {
            "order_id": order["order_id"],
            "reason": reason,
            "percent": percent,
            "refund": refund,
            "needs_approval": refund > 300,
        }

    def issue_refund(self, order_id, amount):
        order_id = order_id.strip().upper()
        if order_id not in self.orders:
            return {"error": f"order {order_id} not found"}
        if any(record["order_id"] == order_id for record in self.refunds):
            return {"error": f"order {order_id} already refunded"}

        record = {
            "order_id": order_id,
            "amount": amount,
            "refund_id": f"RF-{order_id}",
        }
        self.refunds.append(record)
        return record.copy()

    def escalate_to_human(self, order_id, summary):
        order_id = order_id.strip().upper()
        ticket = f"ESC-{len(self.escalations) + 1:03d}"
        self.escalations.append({
            "ticket": ticket,
            "order_id": order_id,
            "summary": summary,
        })
        return {
            "ticket": ticket,
            "message": "A supervisor will call you within 2 hours.",
        }

    def call(self, name, arguments):
        definition = next(
            (tool["function"] for tool in TOOLS if tool["function"]["name"] == name),
            None,
        )
        if definition is None:
            return {"error": f"unknown tool: {name}"}

        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except (ValueError, RecursionError):
                return {"error": "arguments are not valid JSON"}
        if not isinstance(arguments, dict):
            return {"error": "arguments must be an object"}

        parameters = definition["parameters"]
        properties = parameters["properties"]
        for arg in parameters["required"]:
            if arg not in arguments:
                return {"error": f"missing argument: {arg}"}
        for arg, value in arguments.items():
            if arg not in properties:
                return {"error": f"unexpected argument: {arg}"}
            declared_type = properties[arg]["type"]
            if declared_type == "string" and not isinstance(value, str):
                return {"error": f"argument {arg} must be string"}
            if declared_type == "integer" and type(value) is not int:
                return {"error": f"argument {arg} must be integer"}
            allowed = properties[arg].get("enum")
            if allowed is not None and value not in allowed:
                return {"error": f"{arg} must be one of: {', '.join(allowed)}"}

        try:
            return getattr(self, name)(**arguments)
        except Exception as exc:
            return {"error": f"tool failed: {type(exc).__name__}"}
