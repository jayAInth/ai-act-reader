"""Answer a question from the law, or say that the law does not answer it.

    retrieve -> judge -> (rewrite or open a provision, at most twice) -> answer
             -> check every claim against its own source -> correct inexact claims once
             -> answer or "not found"

Three checks guard each claim. Code first compares the quote with the cited passage;
a quote that is not in the law is dropped without asking a model. Then a second model
call sees only the claim and the cited passage, not the question or the draft answer.
Last, code looks up every number of the claim in the cited passage.

A claim that is still inexact after one correction is shown with the checker's objection,
not hidden: leaving out the central sentence misleads more than a flagged one.

The website runs the same loop in TypeScript (web/lib/ask). Prompts and limits are in
data/agent.json, and tests/fixtures/checks.json tests the code checks of both.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from importlib import resources
from typing import Any, Literal

from opentelemetry import trace
from pydantic import BaseModel, Field

from .corpus import Corpus, Passage, detect_language
from .llm import Model
from .search import Searcher, searcher

tracer = trace.get_tracer("aiact")

SETUP: dict[str, Any] = json.loads(
    (resources.files("aiact") / "data" / "agent.json").read_text("utf-8")
)
LIMITS: dict[str, int] = SETUP["limits"]
MAX_EXTRA_ROUNDS = LIMITS["extra_rounds"]
MAX_QUESTION_CHARS = LIMITS["question_chars"]


def prompt(name: str, language: str) -> str:
    """The instructions for one step, from the file shared with the website."""
    text = " ".join(SETUP["prompts"][name]).replace(" \n", "\n")
    text = text.replace("{rules}", " ".join(SETUP["prompts"]["rules"]))
    return text.replace("{language}", SETUP["language_names"][language])


Verdict = Literal["supported", "partly", "unsupported", "quote_not_found", "unknown_source"]


class Judgement(BaseModel):
    """What the judge returns."""

    sufficient: bool = Field(description="The passages contain what is needed to answer.")
    missing: str = Field(description="What is missing, in one short sentence. Empty if nothing.")
    open_provisions: list[str] = Field(
        description="Ids of provisions to read in full, such as art-6 or anx-III. At most 4."
    )
    better_query: str = Field(
        description="A new search query in the words of the law. Empty if not needed."
    )


class Citation(BaseModel):
    passage_id: str
    quote: str = Field(description="Exact words copied from that passage, 5 to 40 words.")


class DraftClaim(BaseModel):
    text: str = Field(description="One statement in the language of the question.")
    citations: list[Citation]


class DraftFact(BaseModel):
    question: str = Field(description="A short question whose answer decides the case.")
    passage_id: str


class Draft(BaseModel):
    """What the writer returns."""

    found: bool = Field(description="False if the passages do not answer the question.")
    claims: list[DraftClaim]
    deciding_facts: list[DraftFact] = Field(
        default=[], description="Only for a question about somebody's own case. Otherwise empty."
    )
    not_covered: str = Field(
        default="", description="What the question asks for and no passage answers. Usually empty."
    )


class Corrections(BaseModel):
    """What the writer returns when it corrects claims."""

    claims: list[DraftClaim]


class ClaimCheck(BaseModel):
    claim: int
    verdict: Literal["supported", "partly", "unsupported"]
    reason: str = Field(description="One short sentence.")


class Checks(BaseModel):
    """What the checker returns."""

    checks: list[ClaimCheck]


class Source(BaseModel):
    passage_id: str
    provision_id: str
    citation: str
    quote: str
    amended: bool


class Claim(BaseModel):
    text: str
    sources: list[Source]
    verdict: Verdict
    reason: str = ""


class Fact(BaseModel):
    """Something the reader has to know about their own case, and why it matters."""

    question: str
    passage_id: str
    provision_id: str
    citation: str


class Previous(BaseModel):
    """The last question and answer, so that a follow-up question makes sense."""

    question: str
    answer: str
    passage_ids: list[str] = []


class Answer(BaseModel):
    question: str
    language: str
    status: Literal["answered", "not_found"]
    claims: list[Claim]
    dropped: list[Claim]
    facts: list[Fact] = []
    not_covered: str = ""
    steps: list[str]
    model: str
    model_calls: int


@dataclass
class State:
    """Everything the loop knows. Nothing is hidden in prompts or globals."""

    question: str
    language: str
    previous: Previous | None = None
    queries: list[str] = field(default_factory=list)
    passages: dict[str, Passage] = field(default_factory=dict)
    steps: list[str] = field(default_factory=list)
    calls: int = 0


def normalise(text: str) -> str:
    """Typography out. A model may write ‘deployer’ as "deployer", so all marks are one."""
    text = re.sub(r"[‘’‚‛'`´“”„‟«»\"]", "'", text)
    text = re.sub(r"[‐‑‒–—]", "-", text)
    return re.sub(r"\s+", " ", text).strip(" .,;:'").lower()


def quote_in(quote: str, passage: Passage) -> bool:
    """True if the quote is really in the passage, ignoring list markers and typography."""
    wanted = normalise(quote)
    if len(wanted) < LIMITS["min_quote_chars"]:
        return False
    lines = passage.full_text.split("\n")
    bare = [re.sub(r"^\(?[0-9a-zA-Z.]{1,5}[.)] ", "", line) for line in lines]
    return any(wanted in normalise(" ".join(text)) for text in (lines, bare))


_SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
_NAMED = re.compile(  # "Article 26(5) and 27", "point 4(a)", "Absatz 1": places, not facts
    r"\b(?:articles?|artikeln?|art\.|annex(?:es)?|anhang|anhänge|recitals?|erwägungsgr\w+"
    r"|paragraphs?|absatz|absätze|points?|nummern?|sections?|abschnitt|chapters?|kapitel"
    r"|regulation|verordnung|directive|richtlinie)\s*(?:\(EU\)\s*)?"
    r"\(?[0-9][\w/.]*\)?(?:\(\w+\))*(?:\s*(?:,|and|or|und|oder|to|bis)\s*[0-9]+\w?(?:\(\w+\))+)*",
    re.IGNORECASE,
)
_NUMBER = re.compile(
    r"([0-9]{1,3}(?:[ \u00a0\u202f.,][0-9]{3})+(?![0-9])|[0-9]+(?:[.,][0-9]+)?)"
    r"(\s*(?:million|mio|billion|milliarde))?",
    re.IGNORECASE,
)
_WORDS = (
    "one two three four five six seven eight nine ten eleven twelve".split(),
    "ein zwei drei vier fünf sechs sieben acht neun zehn elf zwölf".split(),
)


def _numbers(text: str) -> dict[float, str]:
    """Every amount in a text with the way it is written there."""
    text = re.sub(r"([0-9])([⁰¹²³⁴-⁹]+)", lambda m: f"{m[1]}^{m[2].translate(_SUPERSCRIPT)}", text)
    text = re.sub(r"\b([0-9]{1,2})\.([0-9]{1,2})\.([0-9]{4})\b", r"\1 / \3", text)
    out: dict[float, str] = {}
    for number, scale in _NUMBER.findall(text):
        grouped = re.fullmatch(r"[0-9]{1,3}(?:[^0-9][0-9]{3})+", number)
        value = float(re.sub(r"[^0-9]", "", number) if grouped else number.replace(",", "."))
        unit = scale.strip().lower()
        value *= {"": 1, "million": 1e6, "mio": 1e6}.get(unit, 1e9)
        out.setdefault(value, (number + scale).strip())
    return out


def missing_numbers(claim: str, source: str) -> list[str]:
    """Numbers in a claim that its source does not contain. Names of articles do not count."""
    known = set(_numbers(source))
    found = set(re.findall(r"[^\W\d_]+", source.lower()))
    for words in _WORDS:
        known |= {float(n) for n, word in enumerate(words, 1) if word in found}
        if "ein" in words and found & {"eine", "einem", "einen", "einer", "eines"}:
            known.add(1.0)
    return [text for value, text in _numbers(_NAMED.sub(" ", claim)).items() if value not in known]


class Agent:
    def __init__(self, model: Model, get_searcher: Callable[[str], Searcher] = searcher) -> None:
        self.model = model
        self.get_searcher = get_searcher

    def answer(
        self, question: str, language: str | None = None, previous: Previous | None = None
    ) -> Answer:
        question = question.strip()
        if not question:
            raise ValueError("the question is empty")
        if len(question) > MAX_QUESTION_CHARS:
            raise ValueError(f"the question is longer than {MAX_QUESTION_CHARS} characters")
        state = State(question, language or detect_language(question), previous)
        with tracer.start_as_current_span("invoke_agent aiact") as span:
            span.set_attribute("gen_ai.operation.name", "invoke_agent")
            span.set_attribute("gen_ai.agent.name", "aiact")
            result = self._run(state)
            span.set_attribute("aiact.status", result.status)
            span.set_attribute("aiact.model_calls", state.calls)
        return result

    def _run(self, state: State) -> Answer:
        search = self.get_searcher(state.language)
        self._retrieve(state, search, state.question)
        for pid in SETUP["always_read"]:
            # From when a rule applies matters for nearly every question, and nobody asks for it.
            self._add(state, search, pid, None)
        if state.previous:
            # "And for small companies?" has too few words to find anything on its own.
            for pid in state.previous.passage_ids:
                if passage := search.corpus.by_id.get(pid):
                    self._keep(state, passage)
            self._retrieve(state, search, state.previous.question)
        for extra in range(MAX_EXTRA_ROUNDS + 1):
            judgement = self._ask(
                state,
                prompt("judge", state.language),
                f"{_contents(search.corpus)}\n{self._evidence(state)}",
                Judgement,
            )
            if judgement.sufficient:
                state.steps.append("Judge: the passages are enough.")
                break
            state.steps.append(f"Judge: not enough. {judgement.missing}".strip())
            if extra == MAX_EXTRA_ROUNDS or not self._widen(state, search, judgement):
                # The writer still gets a chance to answer or to say "not found".
                break
        draft = self._ask(state, prompt("write", state.language), self._evidence(state), Draft)
        if not draft.found or not draft.claims:
            state.steps.append("Writer: the passages do not answer the question.")
            return self._result(state, [], [], draft)
        state.steps.append(f"Writer: {len(draft.claims)} claims.")
        return self._result(state, *self._verify(state, draft), draft)

    def _ask[T: BaseModel](self, state: State, system: str, user: str, schema: type[T]) -> T:
        state.calls += 1
        return self.model.ask(system, user, schema)

    def _retrieve(self, state: State, search: Searcher, query: str) -> bool:
        state.queries.append(query)
        before = len(state.passages)
        hits = search.search(query, LIMITS["hits_per_round"])
        for hit in hits:
            self._add(state, search, hit.provision_id, hit.passages)
        names = ", ".join(hit.provision_id for hit in hits)
        state.steps.append(f'Search "{query[:120]}": {names or "nothing found"}')
        return len(state.passages) > before

    def _add(
        self, state: State, search: Searcher, pid: str, best: tuple[Passage, ...] | None
    ) -> None:
        """Add a short provision in full, a long one only with its best passages."""
        every = [p for p in search.corpus.passages if p.provision_id == pid]
        words = sum(len(p.text.split()) for p in every)
        chosen: Iterable[Passage]
        if best is None:
            chosen = search.keyword.best_in(pid, state.question, LIMITS["opened_passages"])
        else:
            chosen = every if words <= LIMITS["whole_provision_words"] else best
        for passage in chosen:
            self._keep(state, passage)

    def _keep(self, state: State, passage: Passage) -> None:
        if len(state.passages) < LIMITS["max_passages"]:
            state.passages.setdefault(passage.id, passage)

    def _widen(self, state: State, search: Searcher, judgement: Judgement) -> bool:
        """Open a named provision or search again. Returns False if nothing new came in."""
        before = len(state.passages)
        for pid in judgement.open_provisions[: LIMITS["opened_provisions"]]:
            if pid in search.corpus.provisions:
                self._add(state, search, pid, None)
                state.steps.append(f"Opened {pid}.")
        query = judgement.better_query.strip()
        if query and query not in state.queries:
            self._retrieve(state, search, query)
        return len(state.passages) > before

    def _evidence(self, state: State) -> str:
        parts = [
            f'<passage id="{p.id}" citation="{p.citation}">\n{p.title}\n{p.full_text}\n</passage>'
            for p in state.passages.values()
        ]
        if state.previous:
            earlier = f"{state.previous.question}\n\n{state.previous.answer}"
            earlier = _plain(earlier[: LIMITS["previous_chars"]])
            parts.append(
                f"<earlier_question_and_answer>\n{earlier}\n</earlier_question_and_answer>"
            )
        return "\n".join([*parts, f"<question>\n{_plain(state.question)}\n</question>"])

    def _verify(self, state: State, draft: Draft) -> tuple[list[Claim], list[Claim]]:
        claims = self._check(state, draft.claims)
        # A wrong quote is often a copying mistake, so it gets the same single chance.
        inexact = [
            i
            for i, claim in enumerate(claims)
            if claim.verdict == "partly" or (claim.verdict == "quote_not_found" and claim.sources)
        ]
        if inexact:
            state.steps.append(f"Check: {len(inexact)} claims are inexact, corrected once.")
            blocks = [self._claim_block(state, i, claims[i], claims[i].reason) for i in inexact]
            fixed = self._ask(
                state, prompt("correct", state.language), "\n".join(blocks), Corrections
            )
            # strict=False: if the writer returns fewer claims, the rest stay inexact.
            for i, claim in zip(inexact, self._check(state, fixed.claims), strict=False):
                # A correction that got worse must not remove what was nearly right.
                if claim.verdict in ("supported", "partly"):
                    claims[i] = claim
        kept = [c for c in claims if c.verdict in ("supported", "partly")]
        dropped = [c for c in claims if c not in kept]
        exact = sum(c.verdict == "supported" for c in claims)
        state.steps.append(
            f"Check: {exact} supported, {len(kept) - exact} shown with a caution, "
            f"{len(dropped)} left out."
        )
        return kept, dropped

    def _check(self, state: State, drafts: list[DraftClaim]) -> list[Claim]:
        claims = [self._locate(state, item) for item in drafts]
        # Only claims whose quotes are really in the law are worth a model call.
        located = [c for c in claims if c.verdict == "supported"]
        if located:
            self._entailment(state, located)
        return claims

    def _locate(self, state: State, item: DraftClaim) -> Claim:
        """Find the cited passages and compare the quotes, without a model."""
        sources: list[Source] = []
        verdict: Verdict = "supported" if item.citations else "unknown_source"
        for citation in item.citations:
            passage = state.passages.get(citation.passage_id)
            if passage is None:
                return Claim(text=item.text, sources=sources, verdict="unknown_source")
            if not quote_in(citation.quote, passage):
                verdict = "quote_not_found"
            sources.append(
                Source(
                    passage_id=passage.id,
                    provision_id=passage.provision_id,
                    citation=passage.citation,
                    quote=citation.quote,
                    amended=passage.amended,
                )
            )
        reason = SETUP["quote_reason"][state.language] if verdict == "quote_not_found" else ""
        return Claim(text=item.text, sources=sources, verdict=verdict, reason=reason)

    def _claim_block(self, state: State, number: int, claim: Claim, reason: str = "") -> str:
        ids = dict.fromkeys(s.passage_id for s in claim.sources)
        texts = "\n".join(
            f'<source passage_id="{i}" citation="{state.passages[i].citation}">\n'
            f"{state.passages[i].full_text}\n</source>"
            for i in ids
        )
        note = f"<reason>{_plain(reason)}</reason>\n" if reason else ""
        return f'<claim number="{number}">\n{_plain(claim.text)}\n{note}{texts}\n</claim>'

    def _entailment(self, state: State, claims: list[Claim]) -> None:
        blocks = [self._claim_block(state, n, c) for n, c in enumerate(claims, start=1)]
        system = prompt("check", state.language)
        checks = {c.claim: c for c in self._ask(state, system, "\n".join(blocks), Checks).checks}
        for n, claim in enumerate(claims, start=1):
            check = checks.get(n)
            # A claim the checker skipped counts as unchecked, so it is not shown.
            claim.verdict = check.verdict if check else "unsupported"
            claim.reason = check.reason if check else SETUP["unchecked_reason"][state.language]
            source = "\n".join(
                f"{p.citation}\n{p.title}\n{p.full_text}"
                for p in (state.passages[s.passage_id] for s in claim.sources)
            )
            wrong = missing_numbers(claim.text, source)
            if claim.verdict == "supported" and wrong:
                claim.verdict = "partly"
                claim.reason = SETUP["number_reason"][state.language].replace(
                    "{numbers}", ", ".join(wrong)
                )

    def _result(
        self, state: State, kept: list[Claim], dropped: list[Claim], draft: Draft
    ) -> Answer:
        facts = []
        for fact in draft.deciding_facts[: LIMITS["deciding_facts"]]:
            if kept and (p := state.passages.get(fact.passage_id)):
                facts.append(
                    Fact(
                        question=fact.question,
                        passage_id=p.id,
                        provision_id=p.provision_id,
                        citation=p.citation,
                    )
                )
        return Answer(
            question=state.question,
            language=state.language,
            status="answered" if kept else "not_found",
            claims=kept,
            dropped=dropped,
            facts=facts,
            not_covered=draft.not_covered.strip(),
            steps=state.steps,
            model=self.model.name,
            model_calls=state.calls,
        )


def _plain(text: str) -> str:
    """Untrusted text cannot open or close a tag of the prompt."""
    return text.replace("<", "(").replace(">", ")")


def _contents(corpus: Corpus) -> str:
    """Ids and titles of all articles and annexes, so the judge can open the right one."""
    lines = [
        f"{pid}: {p['title']}" for pid, p in corpus.provisions.items() if p["kind"] != "recital"
    ]
    return "\n".join(["<contents>", *lines, "</contents>"])


NOT_FOUND = {
    "en": "Not found in the EU AI Act.",
    "de": "In der KI-Verordnung nicht gefunden.",
}
CAUTION = {"en": "Not exact:", "de": "Nicht genau:"}
DECIDES = {"en": "What decides your case:", "de": "Was über Ihren Fall entscheidet:"}
NOT_COVERED = {"en": "Not covered by this answer:", "de": "Nicht beantwortet:"}


def as_text(answer: Answer) -> str:
    """Plain text for the terminal."""
    out = []
    if answer.status == "not_found":
        out.append(NOT_FOUND[answer.language])
    for claim in answer.claims:
        out.append(f"- {claim.text}")
        if claim.verdict == "partly":
            out.append(f"    {CAUTION[answer.language]} {claim.reason}")
        out += [f'    [{s.citation}] "{s.quote}"' for s in claim.sources]
    if answer.facts:
        facts = [f"  - {f.question} [{f.citation}]" for f in answer.facts]
        out += ["", DECIDES[answer.language], *facts]
    if answer.not_covered:
        out += ["", f"{NOT_COVERED[answer.language]} {answer.not_covered}"]
    if answer.dropped:
        word = {
            "en": "Left out, because the cited text does not support it:",
            "de": "Weggelassen, weil der zitierte Text es nicht stützt:",
        }[answer.language]
        out += ["", word, *(f"  x {c.text}" for c in answer.dropped)]
    return "\n".join(out)
