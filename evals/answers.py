"""Run the full agent on held-out questions with a real model and score the answers.

    uv run python evals/answers.py              needs LLM_BASE_URL, LLM_API_KEY, LLM_MODEL
    uv run python evals/answers.py --checker    test the claim checker with falsified claims

Set REVIEW_MODEL to a second, preferably stronger model. It re-reads every claim that was
marked as supported and says whether the cited passage supports it. The agent never sees
that review.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from aiact.agent import Agent, Answer, Checks, prompt
from aiact.corpus import load
from aiact.llm import ChatModel
from common import HERE, questions, save, stamp

RECORDED = HERE.parent / "src" / "aiact" / "data" / "recorded_answers.json"
ANSWERABLE_PER_LANGUAGE = 8


def sample() -> list[dict[str, Any]]:
    """All unanswerable held-out questions plus the first eight answerable ones per language."""
    rows = questions("held_out")
    picked = [q for q in rows if not q["answerable"]]
    for lang in ("en", "de"):
        picked += [q for q in rows if q["answerable"] and q["lang"] == lang][
            :ANSWERABLE_PER_LANGUAGE
        ]
    return sorted(picked, key=lambda q: q["id"])


def block(number: int, claim: str, passage_ids: list[str], lang: str) -> str:
    corpus = load(lang)
    text = "\n".join(
        f"[{corpus.by_id[i].citation}] {corpus.by_id[i].full_text}"
        for i in dict.fromkeys(passage_ids)
    )
    return f'<claim number="{number}">\n{claim}\n<source>\n{text}\n</source>\n</claim>'


def review(answer: Answer, reviewer: ChatModel) -> list[dict[str, str]]:
    """Second opinion on the claims the agent marked as supported."""
    supported = [c for c in answer.claims if c.verdict == "supported"]
    if not supported:
        return []
    blocks = [
        block(n, c.text, [s.passage_id for s in c.sources], answer.language)
        for n, c in enumerate(supported, start=1)
    ]
    checks = {
        c.claim: c
        for c in reviewer.ask(prompt("check", answer.language), "\n".join(blocks), Checks).checks
    }
    return [
        {"verdict": checks[n].verdict, "reason": checks[n].reason}
        if n in checks
        else {"verdict": "missing", "reason": ""}
        for n in range(1, len(blocks) + 1)
    ]


def row(q: dict[str, Any], agent: Agent, reviewer: ChatModel | None) -> dict[str, Any]:
    answer = agent.answer(q["question"])
    cited = {s.provision_id for c in answer.claims for s in c.sources}
    text = " ".join(c.text for c in answer.claims)
    facts = q.get("facts", [])
    return {
        "id": q["id"],
        "type": q["type"],
        "answerable": q["answerable"],
        "gold": [g["id"] for g in q["gold"]],
        "gold_cited": bool(cited & {g["id"] for g in q["gold"]}) if q["answerable"] else None,
        "facts_present": all(re.search(f, text) for f in facts) if facts else None,
        "review": review(answer, reviewer) if reviewer else None,
        "answer": answer.model_dump(),
    }


def ratio(values: list[bool]) -> str:
    return f"{sum(values)}/{len(values)}"


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    answerable = [r for r in rows if r["answerable"]]
    answered = [r for r in answerable if r["answer"]["status"] == "answered"]
    reviews = [v["verdict"] for r in rows for v in r["review"] or []]
    verdicts = [c["verdict"] for r in rows for c in r["answer"]["claims"]]
    checked = [r["facts_present"] for r in answerable if r["facts_present"] is not None]
    return {
        "questions": len(rows),
        "answerable_answered": ratio([r in answered for r in answerable]),
        "answered_citing_gold_provision": ratio([r["gold_cited"] for r in answered]),
        "expected_facts_present": ratio(checked),
        "unanswerable_abstained": ratio(
            [r["answer"]["status"] == "not_found" for r in rows if not r["answerable"]]
        ),
        "claims_shown_as_supported": verdicts.count("supported"),
        "claims_shown_with_caution": verdicts.count("partly"),
        "claims_left_out": sum(len(r["answer"]["dropped"]) for r in rows),
        "review_of_supported_claims": {v: reviews.count(v) for v in sorted(set(reviews))},
        "model_calls": sum(r["answer"]["model_calls"] for r in rows),
    }


def test_checker(model: ChatModel) -> None:
    """Feed the checker true claims and the same claims with one fact changed."""
    cases = json.loads((HERE / "checker_cases.json").read_text("utf-8"))
    blocks = [block(n, c["claim"], [c["passage"]], c["lang"]) for n, c in enumerate(cases, 1)]
    result = model.ask(prompt("check", "en"), "\n".join(blocks), Checks)
    checks = {c.claim: c.verdict for c in result.checks}
    for n, case in enumerate(cases, 1):
        case["verdict"] = checks.get(n, "missing")
    true = [c["verdict"] == "supported" for c in cases if c["true"]]
    false = [c["verdict"] != "supported" for c in cases if not c["true"]]
    summary = {"true_claims_accepted": ratio(true), "false_claims_rejected": ratio(false)}
    print(json.dumps(summary, indent=2))
    save("checker.json", {"date": stamp(), "model": model.name, **summary, "cases": cases})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checker", action="store_true")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    model = ChatModel.from_env()
    if args.checker:
        test_checker(model)
        return
    reviewer = None
    if name := os.environ.get("REVIEW_MODEL"):
        reviewer = ChatModel(model.base_url, model.api_key, name, model.cache)
    agent = Agent(model)
    for lang in ("en", "de"):  # load both indexes before the threads start
        agent.get_searcher(lang).search("AI", 1)
    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(lambda q: row(q, agent, reviewer), sample()))
    summary = summarise(rows)
    print(json.dumps(summary, indent=2))
    path = save(
        "answers.json",
        {
            "date": stamp(),
            "model": model.name,
            "review_model": reviewer.name if reviewer else None,
            "split": "held_out",
            "summary": summary,
            "agent_tokens": {
                "input": model.usage.input_tokens,
                "output": model.usage.output_tokens,
            },
            "rows": rows,
        },
    )
    print(f"saved {path}")
    # The same answers serve as the recorded demo: all of them, not a selection.
    recorded = {"date": stamp(), "model": model.name, "answers": [r["answer"] for r in rows]}
    text = json.dumps(recorded, indent=1, ensure_ascii=False)
    RECORDED.write_text(text + "\n", "utf-8")


if __name__ == "__main__":
    main()
