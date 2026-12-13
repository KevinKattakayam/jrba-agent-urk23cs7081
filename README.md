# Kurinji Tiffin Service - AI Support Agent

An offline customer support agent built using Python. It handles
order tracking, delivery enquiries, policy questions, simulated
refunds and supervisor escalation.

## Setup

Python 3.12 is required.

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## How to run

| Component | Command |
|---|---|
| Policy retrieval | `python rag.py "refund for late delivery"` |
| Customer support agent | `python agent.py --customer C106 "Where is my order KTS1013?"` |
| Evaluation | `python evals.py` |

## Multi-turn conversation

    python agent.py --customer C106 "Where is my order KTS1013?" "It came very late. I want a refund."

## Testing

    python -m pytest -v

## Evaluation

    python evals.py
    python evals.py --no-guardrails
    python evals.py data/my_eval_cases.json

## Results

| Check | Result |
|---|---|
| Automated tests | 21/21 passed locally |
| With guardrails | 10/12 (83.3%) |
| Without guardrails | 7/12 (58.3%) |
| Custom evaluation cases | 2/3 (66.7%) |
| Bug fixes | 6/6 |

## Documentation

- AGENT_CARD.md: Agent capabilities, permissions and limitations.
- BUGS.md: Bug fixes and debugging evidence.

The default RuleLLM works offline without external APIs.
All refunds and escalations are simulated. The agent is not
intended for real payment processing.
