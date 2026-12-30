"""Measure search: does the right provision come back in the first five results?

uv run python evals/retrieval.py             full comparison, writes results/retrieval.json
uv run python evals/retrieval.py --gate      fail if hybrid search got worse (used in CI)
uv run python evals/retrieval.py --sweep     dev-set scores for different keyword weights
uv run python evals/retrieval.py --reranker  dev-set score with a reranker (570 MB download)
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from typing import Any

import numpy as np

from aiact import search as engine
from aiact.search import Mode, build_index, cache_dir, default_embedder, passage_texts, searcher
from common import old_chunks, old_provisions, questions, recall_at, reciprocal_rank, save, stamp

OLD_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER = "BAAI/bge-reranker-v2-m3-int8"
# A little below the measured held-out values (0.80 and 0.73), to catch real drops, not noise.
GATE = {"recall_at_5": 0.75, "mrr": 0.65}

Ranker = Callable[[dict[str, Any]], list[set[str]]]


def score(rank: Ranker, rows: list[dict[str, Any]]) -> dict[str, Any]:
    recalls, ranks = [], []
    for q in rows:
        gold = {g["id"] for g in q["gold"]}
        found = rank(q)
        recalls.append(recall_at(found, gold, 5))
        ranks.append(reciprocal_rank(found, gold))
    return {
        "n": len(rows),
        "recall_at_5": round(float(np.mean(recalls)), 3),
        "mrr": round(float(np.mean(ranks)), 3),
        "missed": [q["id"] for q, r in zip(rows, recalls, strict=True) if r < 1],
    }


def new_search(mode: Mode) -> Ranker:
    return lambda q: [{h.provision_id} for h in searcher(q["lang"]).search(q["question"], 10, mode)]


def _embed(texts: list[str]) -> Any:
    from fastembed import TextEmbedding

    model = TextEmbedding(OLD_MODEL, cache_dir=str(cache_dir() / "models"))
    return np.array(list(model.embed(texts, batch_size=16)))


def old_system(dedupe: bool) -> Ranker:
    """The old search, rebuilt from the chunks in git history: vectors only, no filtering.

    It used Chroma's approximate index; this uses exact distances over the same model.
    """
    chunks = {lang: old_chunks(lang) for lang in ("en", "de")}
    vectors = {lang: _embed([c["content"] for c in chunks[lang]]) for lang in chunks}

    def rank(q: dict[str, Any]) -> list[set[str]]:
        order = np.argsort(-(vectors[q["lang"]] @ _embed([q["question"]])[0]), kind="stable")
        found: list[set[str]] = []
        for i in order[:200]:
            ids = old_provisions(chunks[q["lang"]][i])
            if not dedupe or ids not in found:
                found.append(ids)
        return found

    return rank


def old_model_new_corpus() -> Ranker:
    corpora = {lang: searcher(lang).corpus for lang in ("en", "de")}
    vectors = {lang: _embed(passage_texts(c)) for lang, c in corpora.items()}

    def rank(q: dict[str, Any]) -> list[set[str]]:
        order = np.argsort(-(vectors[q["lang"]] @ _embed([q["question"]])[0]), kind="stable")
        ids = dict.fromkeys(corpora[q["lang"]].passages[i].provision_id for i in order)
        return [{pid} for pid in ids]

    return rank


def reranked() -> Ranker:
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    model = TextCrossEncoder(RERANKER, cache_dir=str(cache_dir() / "models"))

    def rank(q: dict[str, Any]) -> list[set[str]]:
        hits = searcher(q["lang"]).search(q["question"], 15, "hybrid")
        texts = [f"{h.passages[0].title}\n{h.passages[0].full_text}" for h in hits]
        scores = list(model.rerank(q["question"], texts, batch_size=8))
        order = sorted(range(len(hits)), key=lambda i: -scores[i])
        return [{hits[i].provision_id} for i in order]

    return rank


def report(name: str, rank: Ranker, answerable: list[dict[str, Any]]) -> dict[str, Any]:
    groups = {
        "held_out": [q for q in answerable if q["split"] == "held_out"],
        "held_out_en": [q for q in answerable if q["split"] == "held_out" and q["lang"] == "en"],
        "held_out_de": [q for q in answerable if q["split"] == "held_out" and q["lang"] == "de"],
        "held_out_unamended": [
            q for q in answerable if q["split"] == "held_out" and not q.get("amended")
        ],
        "dev": [q for q in answerable if q["split"] == "dev"],
    }
    out = {group: score(rank, rows) for group, rows in groups.items()}
    line = "  ".join(f"{g} {s['recall_at_5']:.2f}/{s['mrr']:.2f}" for g, s in out.items())
    print(f"{name:34} {line}")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", action="store_true")
    parser.add_argument("--sweep", action="store_true")
    parser.add_argument("--reranker", action="store_true")
    parser.add_argument("--skip-old", action="store_true")
    args = parser.parse_args()
    for lang in ("en", "de"):
        if not searcher(lang).semantic_ready:
            build_index(lang, default_embedder())
    answerable = [q for q in questions() if q["answerable"]]
    dev = [q for q in answerable if q["split"] == "dev"]

    if args.sweep:
        for weight in (0.0, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0):
            engine.KEYWORD_WEIGHT = weight
            print(weight, score(new_search("hybrid"), dev))
        return
    if args.reranker:
        plain, extra = score(new_search("hybrid"), dev), score(reranked(), dev)
        print("hybrid           ", plain, "\nhybrid + reranker", extra)
        result = {"date": stamp(), "split": "dev", "reranker": RERANKER}
        save("reranker.json", {**result, "hybrid": plain, "hybrid_reranked": extra})
        return
    if args.gate:
        held_out = score(new_search("hybrid"), [q for q in answerable if q["split"] == "held_out"])
        print(held_out)
        failed = [k for k, floor in GATE.items() if held_out[k] < floor]
        if failed:
            raise SystemExit(f"search quality dropped below the gate: {', '.join(failed)} {GATE}")
        return

    print("recall@5 / MRR@10")
    systems: dict[str, Any] = {}
    if not args.skip_old:
        systems["old_system"] = report("old system", old_system(False), answerable)
        systems["old_system_deduplicated"] = report(
            "old system, repeats removed", old_system(True), answerable
        )
    systems["old_model_new_corpus"] = report(
        "old model on the new corpus", old_model_new_corpus(), answerable
    )
    systems["keyword"] = report("keyword (BM25)", new_search("keyword"), answerable)
    systems["semantic"] = report("multilingual vectors", new_search("semantic"), answerable)
    systems["hybrid"] = report("hybrid (used by default)", new_search("hybrid"), answerable)
    path = save(
        "retrieval.json",
        {
            "date": stamp(),
            "questions": "author-written, see evals/questions.jsonl",
            "embedding_model": default_embedder().name,
            "old_embedding_model": OLD_MODEL,
            "systems": systems,
        },
    )
    print(f"saved {path}")


if __name__ == "__main__":
    main()
