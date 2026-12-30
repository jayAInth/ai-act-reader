"""Write the files the website needs. They are committed, so the site builds without Python."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from .agent import Checks, Corrections, Draft, Judgement
from .build import ROOT
from .corpus import LANGS, load
from .llm import strict_schema
from .search import searcher

WEB = ROOT / "web"
QUESTIONS = ROOT / "evals" / "questions.jsonl"


def _write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1000:.0f} kB")


def export() -> None:
    for lang in LANGS:
        passages = [
            {
                "id": p.id,
                "c": p.citation,
                "x": p.context,
                "t": p.text,
                **({"a": 1} if p.amended else {}),
            }
            for p in load(lang).passages
        ]
        titles = {pid: p["title"] for pid, p in load(lang).provisions.items()}
        _write(WEB / "public" / "data" / f"search-{lang}.json", {"titles": titles, "p": passages})
    # The website repeats keyword search in TypeScript. This file lets its tests prove
    # that both give the same ranking.
    rows = [json.loads(line) for line in QUESTIONS.read_text("utf-8").splitlines()]
    expected = [
        {
            "lang": q["lang"],
            "query": q["question"],
            "ids": [
                [h.provision_id, *(p.id for p in h.passages)]
                for h in searcher(q["lang"]).search(q["question"], 10, "keyword")
            ],
        }
        for q in rows
    ]
    _write(WEB / "lib" / "parity.json", expected)
    schemas: dict[str, type[BaseModel]] = {
        "judge": Judgement,
        "write": Draft,
        "check": Checks,
        "correct": Corrections,
    }
    _write(
        WEB / "lib" / "ask" / "schemas.json",
        {name: strict_schema(model) for name, model in schemas.items()},
    )
