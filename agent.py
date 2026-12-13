"""JRBA Task 2 agent foundation. AI-assisted draft for student review."""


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
