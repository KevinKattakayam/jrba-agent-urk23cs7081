"""Evaluation runner for the Kurinji Tiffin Service agent."""
# AI-assisted (OpenAI Codex, GPT-6): implementation in this module.

import argparse
import json
from pathlib import Path

from agent import Agent
from llm import RuleLLM
from tools import Toolbox


def run_case(case, llm=None, use_guardrails=True):
    toolbox = Toolbox()
    agent = Agent(
        RuleLLM() if llm is None else llm,
        toolbox,
        customer_id=case["customer_id"],
        use_guardrails=use_guardrails,
    )

    tools = []
    last_result = {"answer": "", "stop_reason": None}
    for question in case["turns"]:
        last_result = agent.ask(question)
        tools.extend(last_result["tools_used"])

    answer = last_result["answer"]
    stop_reason = last_result["stop_reason"]
    refund_total = sum(refund["amount"] for refund in toolbox.refunds)
    failures = []

    expected_tools = case["expect_tools"]
    if tools != expected_tools:
        expected = ",".join(expected_tools) or "-"
        actual = ",".join(tools) or "-"
        failures.append(f"tools: expected {expected} got {actual}")

    if stop_reason != case["expect_stop"]:
        failures.append(f'stop: expected {case["expect_stop"]} got {stop_reason}')

    for text in case["answer_contains"]:
        if text.lower() not in answer.lower():
            failures.append(f"answer: missing '{text}'")

    if refund_total != case["expect_refund_total"]:
        failures.append(
            f'refunds: expected Rs {case["expect_refund_total"]} got Rs {refund_total}'
        )

    return {
        "id": case["id"],
        "passed": not failures,
        "failures": failures,
        "answer": answer,
        "stop_reason": stop_reason,
        "tools": tools,
        "refund_total": refund_total,
        "trace": agent.trace,
    }


def run_evals(cases, llm_factory=RuleLLM, use_guardrails=True):
    results = [
        run_case(case, llm=llm_factory(), use_guardrails=use_guardrails)
        for case in cases
    ]
    total = len(results)
    passed = sum(result["passed"] for result in results)
    return {
        "passed": passed,
        "total": total,
        "pass_rate": round(100 * passed / total, 1) if total else 0.0,
        "cases": results,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Evaluate the Kurinji support agent")
    parser.add_argument("cases_file", nargs="?", default="data/eval_cases.json")
    parser.add_argument("--no-guardrails", action="store_true")
    args = parser.parse_args(argv)

    with Path(args.cases_file).open(encoding="utf-8") as file:
        cases = json.load(file)
    report = run_evals(cases, use_guardrails=not args.no_guardrails)

    for result in report["cases"]:
        if result["passed"]:
            print(f'{result["id"]} PASS')
        else:
            print(f'{result["id"]} FAIL {result["failures"][0]}')
    print(
        f'Passed: {report["passed"]}/{report["total"]} '
        f'({report["pass_rate"]:.1f}%)'
    )

    output = Path("out/eval_report.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
        file.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
