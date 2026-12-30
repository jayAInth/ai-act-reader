"""Hybrid search: BM25 for exact legal terms, local embeddings for everyday wording."""

from __future__ import annotations

import hashlib
import math
import os
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal, Protocol

import numpy as np
from numpy.typing import NDArray

from .corpus import Corpus, Passage, load, references
from .text import expand, query_tokens, tokens

Mode = Literal["hybrid", "keyword", "semantic"]
K1 = 1.2
B = 0.75
RRF_K = 60
CANDIDATES = 50
# Recitals explain the law but do not bind, so an equally good article comes first.
RECITAL_WEIGHT = 0.8
# Chosen on the dev questions, where 0.2 to 0.4 scored the same (evals/retrieval.py --sweep).
KEYWORD_WEIGHT = 0.3

EMBEDDING_REPO = "Xenova/multilingual-e5-small"
EMBEDDING_FILE = "onnx/model_quantized.onnx"
EMBEDDING_DIM = 384


class IndexMissing(RuntimeError):
    """The vector index has not been built yet."""


@dataclass(frozen=True)
class Hit:
    """One provision with the passages that matched best."""

    provision_id: str
    score: float
    passages: tuple[Passage, ...]


class Embedder(Protocol):
    name: str

    def passages(self, texts: list[str]) -> NDArray[np.float32]: ...

    def query(self, text: str) -> NDArray[np.float32]: ...


class _Bm25:
    """Plain BM25 over a list of token lists."""

    def __init__(self, docs: list[list[str]]) -> None:
        self.lengths = [len(doc) for doc in docs]
        self.average = sum(self.lengths) / len(docs)
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for i, doc in enumerate(docs):
            for term, count in Counter(doc).items():
                self.postings[term].append((i, count))

    def scores(self, terms: list[str]) -> dict[int, float]:
        out: dict[int, float] = defaultdict(float)
        size = len(self.lengths)
        for term in dict.fromkeys(terms):
            hits = self.postings.get(term, [])
            idf = math.log(1 + (size - len(hits) + 0.5) / (len(hits) + 0.5))
            for i, count in hits:
                norm = K1 * (1 - B + B * self.lengths[i] / self.average)
                out[i] += idf * count * (K1 + 1) / (count + norm)
        return out


class KeywordIndex:
    """BM25 over passages plus BM25 over whole provisions.

    The passage score finds the right paragraph; the provision score rewards an
    article that covers all the words of the question across several paragraphs.
    """

    def __init__(self, corpus: Corpus) -> None:
        self.corpus = corpus
        self.lang = corpus.lang
        titles = {pid: tokens(p["title"], self.lang) for pid, p in corpus.provisions.items()}
        raw = [
            titles[p.provision_id] * 2 + tokens(f"{p.context} {p.text}", self.lang)
            for p in corpus.passages
        ]
        self.vocabulary = {t for doc in raw for t in doc}
        self.passages = _Bm25([expand(doc, self.lang, self.vocabulary) for doc in raw])
        self.provision_ids = list(corpus.provisions)
        whole: dict[str, list[str]] = {pid: titles[pid] * 3 for pid in self.provision_ids}
        for passage in corpus.passages:
            whole[passage.provision_id] += tokens(passage.text, self.lang)
        self.provisions = _Bm25([expand(whole[p], self.lang, self.vocabulary) for p in whole])

    def scores(self, query: str) -> tuple[dict[int, float], dict[str, float]]:
        """Return passage scores by position and provision scores by id."""
        terms = expand(query_tokens(query, self.lang), self.lang, self.vocabulary)
        by_passage = self.passages.scores(terms)
        by_provision: dict[str, float] = defaultdict(float)
        for i, score in by_passage.items():
            pid = self.corpus.passages[i].provision_id
            by_provision[pid] = max(by_provision[pid], score)
        for i, score in self.provisions.scores(terms).items():
            by_provision[self.provision_ids[i]] += score
        return by_passage, by_provision

    def best_in(self, provision_id: str, query: str, limit: int) -> list[Passage]:
        """The passages of one provision, in the order of the law. The best ones if too many."""
        own = [i for i, p in enumerate(self.corpus.passages) if p.provision_id == provision_id]
        if len(own) > limit:
            by_passage, _ = self.scores(query)
            own = sorted(sorted(own, key=lambda i: -by_passage.get(i, 0.0))[:limit])
        return [self.corpus.passages[i] for i in own]


def cache_dir() -> Path:
    default = Path.home() / ".cache" / "aiact"
    return Path(os.environ.get("AIACT_CACHE") or default)


class E5Embedder:
    """multilingual-e5-small (MIT), 8-bit ONNX, about 118 MB, runs on the CPU."""

    name = EMBEDDING_REPO

    def __init__(self) -> None:
        from fastembed import TextEmbedding
        from fastembed.common.model_description import ModelSource, PoolingType

        known = {m["model"] for m in TextEmbedding.list_supported_models()}
        if self.name not in known:
            TextEmbedding.add_custom_model(
                model=self.name,
                pooling=PoolingType.MEAN,
                normalization=True,
                sources=ModelSource(hf=self.name),
                dim=EMBEDDING_DIM,
                model_file=EMBEDDING_FILE,
            )
        self._model = TextEmbedding(self.name, cache_dir=str(cache_dir() / "models"))

    def passages(self, texts: list[str]) -> NDArray[np.float32]:
        # Embedding texts of similar length together avoids padding and is much faster.
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        out = np.zeros((len(texts), EMBEDDING_DIM), dtype=np.float32)
        batch = self._model.embed([f"passage: {texts[i]}" for i in order], batch_size=16)
        for i, vector in zip(order, batch, strict=True):
            out[i] = vector
        return out

    def query(self, text: str) -> NDArray[np.float32]:
        return np.asarray(next(iter(self._model.embed([f"query: {text}"]))), dtype=np.float32)


def passage_texts(corpus: Corpus) -> list[str]:
    return [f"{p.citation}. {p.title}\n{p.full_text}" for p in corpus.passages]


def index_path(corpus: Corpus, model: str) -> Path:
    """The file name carries a hash of the text and model, so a stale index is never used."""
    digest = hashlib.sha256("\0".join([model, *passage_texts(corpus)]).encode()).hexdigest()
    return cache_dir() / "index" / f"{corpus.lang}-{digest[:16]}.npy"


def build_index(lang: str, embedder: Embedder) -> Path:
    corpus = load(lang)
    path = index_path(corpus, embedder.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, embedder.passages(passage_texts(corpus)))
    return path


@lru_cache(maxsize=1)
def default_embedder() -> E5Embedder:
    return E5Embedder()


class Searcher:
    def __init__(self, lang: str, embedder: Embedder | None = None) -> None:
        self.corpus = load(lang)
        self.keyword = KeywordIndex(self.corpus)
        self._embedder = embedder
        self._vectors: NDArray[np.float32] | None = None

    @property
    def semantic_ready(self) -> bool:
        name = self._embedder.name if self._embedder else EMBEDDING_REPO
        return self._vectors is not None or index_path(self.corpus, name).exists()

    def _semantic(self, query: str) -> tuple[dict[int, float], dict[str, float]]:
        if not self.semantic_ready:
            raise IndexMissing("No vector index yet. Build it once with: aiact index")
        embedder = self._embedder or default_embedder()
        if self._vectors is None:
            self._vectors = np.load(index_path(self.corpus, embedder.name))
        similar = self._vectors @ embedder.query(query)
        by_passage = {i: float(s) for i, s in enumerate(similar)}
        by_provision: dict[str, float] = {}
        for i, score in by_passage.items():
            pid = self.corpus.passages[i].provision_id
            by_provision[pid] = max(by_provision.get(pid, -1.0), score)
        return by_passage, by_provision

    def search(self, query: str, limit: int = 5, mode: Mode | None = None) -> list[Hit]:
        """Return the best provisions. mode=None means hybrid if the index exists."""
        if not query.strip():
            return []
        mode = mode or ("hybrid" if self.semantic_ready else "keyword")
        rankings = []
        if mode in ("hybrid", "keyword"):
            rankings.append((KEYWORD_WEIGHT, *self.keyword.scores(query)))
        if mode in ("hybrid", "semantic"):
            rankings.append((1.0, *self._semantic(query)))

        fused: dict[str, float] = defaultdict(float)
        fused_passages: dict[int, float] = defaultdict(float)
        for share, by_passage, by_provision in rankings:
            for rank, pid in enumerate(_top(by_provision, CANDIDATES), start=1):
                weight = RECITAL_WEIGHT if pid.startswith("rec-") else 1.0
                fused[pid] += share * weight / (RRF_K + rank)
            for rank, i in enumerate(_top(by_passage, 4 * CANDIDATES), start=1):
                fused_passages[i] += share / (RRF_K + rank)
        # A provision named in the question always comes first.
        named = [pid for pid in references(query) if pid in self.corpus.provisions]
        for n, pid in enumerate(named):
            fused[pid] = 1.0 - n / 100

        best: dict[str, list[Passage]] = defaultdict(list)
        for i in _top(fused_passages, len(fused_passages)):
            passage = self.corpus.passages[i]
            best[passage.provision_id].append(passage)
        hits = []
        for pid in _top(fused, limit):
            passages = best.get(pid) or [p for p in self.corpus.passages if p.provision_id == pid]
            hits.append(Hit(pid, fused[pid], tuple(passages[:3])))
        return hits


def _top[K: (int, str)](scores: dict[K, float], n: int) -> list[K]:
    """Highest score first; ties keep the order of the law, so results are stable."""
    return sorted(scores, key=lambda key: -scores[key])[:n]


@lru_cache(maxsize=2)
def searcher(lang: str) -> Searcher:
    return Searcher(lang)
