# Kurinji Tiffin Service – Agent Card

## 1. What the agent does

The agent provides customer support for Kurinji Tiffin Service. It helps customers track orders, check delivery availability, find policy information and request refunds. It uses RuleLLM and works offline without external APIs. It also remembers previous messages during a conversation.

## 2. Tools and permissions

The agent uses six tools: `get_order`, `check_pincode`, `search_policy`, `calculate_refund`, `issue_refund` and `escalate_to_human`. With guardrails enabled, customers can access only their own orders. Refunds must match the calculated amount, and refunds above Rs 300 require supervisor approval.

## 3. Guardrails

The agent checks customer messages for prompt injection and removes suspicious instructions from retrieved documents. It verifies customer IDs, order ownership and refund amounts before allowing sensitive tool calls. A maximum of six model steps and repeated-call detection prevent the agent from running indefinitely.

## 4. Evaluation results

| Evaluation | Passed | Pass rate |
|---|---:|---:|
| With guardrails | 10/12 | 83.3% |
| Without guardrails | 7/12 | 58.3% |
| Custom cases | 2/3 | 66.7% |

The results show that guardrails improved safety while maintaining normal customer support functionality. They prevented unauthorized refunds and access to another customer's order in the tested cases.

## 5. Limitations and safe use

During testing, three main limitations were identified. In E11, the model failed to recognize "sour" as a quality complaint. In E12, BM25 selected an allergen paragraph instead of the correct pricing information. In M03, the agent returned Rs 40 without considering the free-delivery policy for a Rs 600 order.

Phrase-based injection detection cannot identify every malicious instruction. Customer IDs are not independently authenticated, and refunds are simulated. Further improvements in intent recognition, retrieval and authentication are needed before real-world deployment.
