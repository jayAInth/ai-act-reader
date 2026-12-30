"""Question set and scoring shared by the evaluation scripts."""

from __future__ import annotations

import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
RESULTS = HERE / "results"
OLD_COMMIT = "0611f94"  # the version of this project before the rebuild


def questions(split: str | None = None) -> list[dict[str, Any]]:
    rows = [json.loads(x) for x in (HERE / "questions.jsonl").read_text("utf-8").splitlines()]
    return [q for q in rows if split in (None, q["split"])]


def recall_at(found: list[set[str]], gold: set[str], k: int) -> float:
    seen = set().union(*found[:k]) if found[:k] else set()
    return len(gold & seen) / len(gold)


def reciprocal_rank(found: list[set[str]], gold: set[str], k: int = 10) -> float:
    return next((1 / n for n, ids in enumerate(found[:k], start=1) if ids & gold), 0.0)


def old_provisions(chunk: dict[str, Any]) -> set[str]:
    """Map a chunk id of the old corpus to provision ids of the new one."""
    chunk_id = chunk["chunk_id"]
    if match := re.match(r"article_(?:Artikel )?(\d+)", chunk_id):
        return {f"art-{match[1]}"}
    if match := re.match(r"annex_anx_([IVX]+)", chunk_id):
        return {f"anx-{match[1]}"}
    if chunk_id.startswith("recital_"):
        return {f"rec-{n}" for n in chunk["metadata"]["recital_numbers"]}
    raise ValueError(f"unknown old chunk id {chunk_id!r}")


def old_chunks(lang: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for kind in ("articles", "recitals", "annexes"):
        spec = f"{OLD_COMMIT}:data/chunks/{kind}_{lang}.json"
        run = subprocess.run(["git", "show", spec], capture_output=True, cwd=HERE, check=False)
        if run.returncode:
            raise SystemExit(
                f"Cannot read {spec}. The old-system baseline needs the full git history "
                "(git clone without --depth). Use --skip-old to leave it out."
            )
        chunks = json.loads(run.stdout)
        # The committed database held every English article chunk twice (404 rows, 202 distinct).
        out += chunks * 2 if (kind, lang) == ("articles", "en") else chunks
    return out


def stamp() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%d")


def save(name: str, data: dict[str, Any]) -> Path:
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / name
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf-8")
    return path
