import "server-only";
import type { z } from "zod";
import setup from "@/data/agent.json";
import type { Step } from "@/lib/live/route";
import { askJson, inputChars } from "@/lib/live/llm";
import de from "@/public/data/search-de.json";
import en from "@/public/data/search-en.json";
import { KeywordSearch, type Lang, type Passage, type SearchData, provisionOf } from "@/lib/search";
import { missingNumbers, quoteIn } from "./checks";
import exported from "./schemas.json";
import { type DraftClaim, schemas } from "./schemas";
import type { Answer, AskInput, Claim, Fact, Previous } from "./types";

// The same loop as src/aiact/agent.py, cut into steps. One request does one model call, so
// no request comes near the time limit of the host and the visitor sees real progress.
// Between two steps the state travels through the browser, signed (see app/api/ask).

const { limits } = setup;
type Phase = "judge" | "write" | "check" | "correct" | "recheck";
export type State = {
  id: string;
  question: string;
  language: Lang;
  previous?: Previous;
  phase: Phase;
  round: number;
  queries: string[];
  passageIds: string[];
  /** What the model asked to read. It goes first when a request has no room for everything. */
  opened: string[];
  steps: string[];
  claims: Claim[];
  /** Positions of the claims under correction, and their new versions. */
  inexact: number[];
  fixed: Claim[];
  facts: Fact[];
  notCovered: string;
};
type Tools = { step: Step; signal?: AbortSignal };

class Law {
  readonly search: KeywordSearch;
  readonly byId: Map<string, Passage>;
  readonly contents: string;
  constructor(
    readonly data: SearchData,
    lang: Lang,
  ) {
    this.search = new KeywordSearch(data, lang);
    this.byId = new Map(data.p.map((p) => [p.id, p]));
    const lines = Object.entries(data.titles)
      .filter(([id]) => !id.startsWith("rec-"))
      .map(([id, title]) => `${id}: ${title}`);
    this.contents = ["<contents>", ...lines, "</contents>"].join("\n");
  }
}
const laws = new Map<Lang, Law>();
function law(lang: Lang): Law {
  let found = laws.get(lang);
  if (!found) laws.set(lang, (found = new Law((lang === "de" ? de : en) as SearchData, lang)));
  return found;
}

export const fullText = (p: Passage) => (p.x ? `${p.x}\n${p.t}` : p.t);
/** Untrusted text cannot open or close a tag of the prompt. */
const plain = (text: string) => text.replaceAll("<", "(").replaceAll(">", ")");
const count = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

export function prompt(name: "judge" | "write" | "correct" | "check", lang: Lang): string {
  return setup.prompts[name]
    .join(" ")
    .replaceAll(" \n", "\n")
    .replaceAll("{rules}", setup.prompts.rules.join(" "))
    .replaceAll("{language}", setup.language_names[lang]);
}

/** Add a short provision in full, a long one only with its best passages. */
function add(state: State, passages: Passage[]): void {
  for (const p of passages) {
    if (state.passageIds.length >= limits.max_passages) return;
    if (!state.passageIds.includes(p.id)) state.passageIds.push(p.id);
  }
}

function find(state: State, query: string): string[] {
  state.queries.push(query);
  const { search } = law(state.language);
  const hits = search.search(query, limits.hits_per_round);
  for (const hit of hits) {
    const all = search.all(hit.provisionId);
    const words = all.reduce((n, p) => n + p.t.split(/\s+/).length, 0);
    add(state, words <= limits.whole_provision_words ? all : hit.passages);
  }
  return hits.map((h) => h.provisionId);
}

export function begin(input: AskInput, id: string): State {
  const state: State = {
    id,
    question: input.question,
    language: input.language,
    previous: input.previous,
    phase: "judge",
    round: 0,
    queries: [],
    passageIds: [],
    opened: [],
    steps: [],
    claims: [],
    inexact: [],
    fixed: [],
    facts: [],
    notCovered: "",
  };
  find(state, input.question);
  const { byId, search } = law(state.language);
  for (const id of setup.always_read) {
    // From when a rule applies matters for nearly every question, and nobody asks for it.
    add(state, search.bestIn(id, state.question, limits.opened_passages));
  }
  if (input.previous) {
    // "And for small companies?" has too few words to find anything on its own.
    add(state, input.previous.passageIds.flatMap((x) => byId.get(x) ?? []));
    find(state, input.previous.question);
  }
  const places = provisionsRead(state);
  state.steps.push(places ? `Searched the Act: ${count(places, "place")} may fit` : "Searched the Act: no direct match");
  return state;
}

export const placesRead = (state: State) => [...new Set(state.passageIds.map(provisionOf))];
const provisionsRead = (state: State) => placesRead(state).length;

/** What the next step will do, in the words shown to the visitor. */
export function upcoming(state: State): { id: string; label: string } {
  const label = {
    judge: `${state.round ? "Opened more of the Act, reading" : "Reading"} ${count(sent(state, law(state.language).contents.length).length, "passage")}`,
    write: "Writing the answer",
    check: `Checking ${count(state.claims.filter(located).length, "statement")} against the law`,
    correct: `Making ${count(state.inexact.length, "statement")} more exact`,
    recheck: "Checking again",
  }[state.phase];
  return { id: `${state.phase}-${state.round}`, label };
}

const located = (c: Claim) => c.verdict === "supported";
const shown = (c: Claim) => c.verdict === "supported" || c.verdict === "partly";

/** Do one step. Returns the answer when there is nothing left to do. */
export async function advance(state: State, tools: Tools): Promise<Answer | undefined> {
  const { id, label } = upcoming(state);
  tools.step(id, label);
  state.steps.push(label);
  const finished = await PHASES[state.phase](state, tools);
  tools.step(id, label, "done");
  return finished ? answerOf(state) : undefined;
}

/** A free service with small requests also has few of them per minute. One round of extra reading leaves room for the answer. */
const extraRounds = () => (inputChars() === Infinity ? limits.extra_rounds : 1);

const PHASES: Record<Phase, (state: State, tools: Tools) => Promise<boolean>> = {
  async judge(state, tools) {
    const { contents } = law(state.language);
    const verdict = await ask("judge", state, `${contents}\n${evidence(state, contents.length)}`, tools);
    const more = !verdict.sufficient && state.round < extraRounds() && widen(state, verdict);
    if (more) state.round += 1;
    // Nothing new, or no round left to ask for more: the writer still gets a chance to answer or to say "not found".
    if (!more || state.round >= extraRounds()) {
      if (more) state.steps.push(upcoming(state).label);
      state.phase = "write";
    }
    return false;
  },

  async write(state, tools) {
    const draft = await ask("write", state, evidence(state), tools);
    state.notCovered = draft.not_covered.trim();
    if (!draft.found || !draft.claims.length) return true;
    state.claims = draft.claims.slice(0, 8).map((c) => locate(state, c));
    state.facts = draft.deciding_facts.slice(0, limits.deciding_facts).flatMap((fact) => {
      const p = passage(state, fact.passage_id);
      return p
        ? [{ question: fact.question, passage_id: p.id, provision_id: provisionOf(p.id), citation: p.c }]
        : [];
    });
    if (state.claims.some(located)) {
      state.phase = "check";
      return false;
    }
    return toCorrection(state);
  },

  async check(state, tools) {
    await check(state, state.claims.filter(located), tools);
    return toCorrection(state);
  },

  async correct(state, tools) {
    const blocks = state.inexact.map((i) => block(state, i, state.claims[i]!, state.claims[i]!.reason));
    const { claims } = await ask("correct", state, blocks.join("\n"), tools);
    state.fixed = claims.slice(0, state.inexact.length).map((c) => locate(state, c));
    state.phase = "recheck";
    return !state.fixed.some(located);
  },

  async recheck(state, tools) {
    await check(state, state.fixed.filter(located), tools);
    state.fixed.forEach((claim, n) => {
      // A correction that got worse must not remove what was nearly right.
      if (shown(claim)) state.claims[state.inexact[n]!] = claim;
    });
    return true;
  },
};

/** Choose what is worth correcting. Returns true if there is nothing. */
function toCorrection(state: State): boolean {
  // A wrong quote is often a copying mistake, so it gets the same single chance.
  state.inexact = state.claims.flatMap((c, i) =>
    c.verdict === "partly" || (c.verdict === "quote_not_found" && c.sources.length) ? [i] : [],
  );
  state.phase = "correct";
  return !state.inexact.length;
}

async function ask<K extends "judge" | "write" | "check" | "correct">(
  name: K,
  state: State,
  user: string,
  tools: Tools,
): Promise<z.infer<(typeof schemas)[K]>> {
  const { data } = await askJson({
    system: prompt(name, state.language),
    user,
    schema: schemas[name],
    jsonSchema: exported[name],
    // The check can have its own model: a stronger one, or one that is free while the first is busy. Without one it uses LLM_MODEL.
    tier: name === "check" ? "large" : undefined,
    maxTokens: 8_000,
    timeoutMs: 50_000,
    signal: tools.signal,
  });
  return data as z.infer<(typeof schemas)[K]>;
}

function widen(state: State, verdict: { open_provisions: string[]; better_query: string }): boolean {
  const before = state.passageIds.length;
  const { data, search } = law(state.language);
  const query = verdict.better_query.trim().slice(0, 300);
  // Models also name a paragraph, such as art-5-2. The whole article is opened then.
  for (const id of [...new Set(verdict.open_provisions.map(provisionOf))].slice(0, limits.opened_provisions)) {
    if (Object.hasOwn(data.titles, id)) {
      state.opened.push(id);
      add(state, search.bestIn(id, `${state.question} ${query}`, limits.opened_passages));
    }
  }
  if (query && !state.queries.includes(query)) {
    find(state, query);
    state.steps.push(`Searched again for "${query}"`);
  }
  return state.passageIds.length > before;
}

/** Only passages this run has read can be cited. */
function passage(state: State, id: string): Passage | undefined {
  return state.passageIds.includes(id) ? law(state.language).byId.get(id) : undefined;
}

const tagged = (p: Passage, title = "") => `<passage id="${p.id}" citation="${p.c}">\n${title}\n${fullText(p)}\n</passage>`;

/**
 * Some services refuse long requests. Then only the best passages go along: first the best one of every
 * place, then the second best of each, and so on. Most of the room is for the places the model asked for.
 */
export function fitting(state: State, room: number): string[] {
  if (room === Infinity) return state.passageIds;
  const { byId, data, search } = law(state.language);
  const places = new Map<string, string[]>();
  for (const id of search.ranked(state.passageIds, [state.question, ...state.queries].join(" "))) {
    const place = provisionOf(id);
    places.set(place, [...(places.get(place) ?? []), id]);
  }
  const kept = new Set<string>();
  let used = 0;
  const fill = (from: [string, string[]][], limit: number) => {
    for (let turn = 0; from.some(([, ids]) => ids.length > turn); turn++) {
      for (const [place, ids] of from) {
        const p = byId.get(ids[turn] ?? "");
        if (!p || kept.has(p.id)) continue;
        const size = tagged(p, data.titles[place]).length + 1;
        if (used + size > limit) continue;
        used += size;
        kept.add(p.id);
      }
    }
  };
  fill([...places].filter(([place]) => state.opened.includes(place)), room * 0.7);
  fill([...places], room);
  return state.passageIds.filter((id) => kept.has(id));
}

/** The passages that really go to the model. */
const sent = (state: State, taken = 0) =>
  fitting(state, Math.max(4_000, inputChars() - taken - state.question.length - (state.previous ? limits.previous_chars : 0)));

function evidence(state: State, taken = 0): string {
  const { data } = law(state.language);
  const parts = sent(state, taken).flatMap((id) => {
    const p = passage(state, id);
    return p ? [tagged(p, data.titles[provisionOf(p.id)])] : [];
  });
  if (state.previous) {
    const earlier = `${state.previous.question}\n\n${state.previous.answer}`.slice(0, limits.previous_chars);
    parts.push(`<earlier_question_and_answer>\n${plain(earlier)}\n</earlier_question_and_answer>`);
  }
  return [...parts, `<question>\n${plain(state.question)}\n</question>`].join("\n");
}

/** Find the cited passages and compare the quotes, without a model. */
function locate(state: State, draft: DraftClaim): Claim {
  const claim: Claim = { text: draft.text, sources: [], verdict: "supported", reason: "" };
  if (!draft.citations.length) return { ...claim, verdict: "unknown_source" };
  for (const { passage_id, quote } of draft.citations) {
    const p = passage(state, passage_id);
    if (!p) return { ...claim, verdict: "unknown_source" };
    if (!quoteIn(quote, fullText(p))) {
      claim.verdict = "quote_not_found";
      claim.reason = setup.quote_reason[state.language];
    }
    claim.sources.push({ passage_id: p.id, provision_id: provisionOf(p.id), citation: p.c, quote });
  }
  return claim;
}

const cited = (state: State, claim: Claim) =>
  [...new Set(claim.sources.map((s) => s.passage_id))].flatMap((id) => passage(state, id) ?? []);

function block(state: State, number: number, claim: Claim, reason = ""): string {
  const texts = cited(state, claim).map(
    (p) => `<source passage_id="${p.id}" citation="${p.c}">\n${fullText(p)}\n</source>`,
  );
  const note = reason ? `<reason>${plain(reason)}</reason>\n` : "";
  return `<claim number="${number}">\n${plain(claim.text)}\n${note}${texts.join("\n")}\n</claim>`;
}

/** A second call sees the claims and their passages, but not the question or the draft. */
async function check(state: State, claims: Claim[], tools: Tools): Promise<void> {
  const { data } = law(state.language);
  const batches: string[] = [];
  claims.forEach((claim, n) => {
    const text = block(state, n + 1, claim);
    const last = batches.at(-1);
    if (last !== undefined && last.length + text.length < inputChars()) batches[batches.length - 1] = `${last}\n${text}`;
    else batches.push(text);
  });
  const checks = (await Promise.all(batches.map((text) => ask("check", state, text, tools)))).flatMap((r) => r.checks);
  claims.forEach((claim, n) => {
    const found = checks.findLast((c) => c.claim === n + 1);
    // A claim the checker skipped counts as unchecked, so it is not shown.
    claim.verdict = found?.verdict ?? "unsupported";
    claim.reason = found?.reason ?? setup.unchecked_reason[state.language];
    const source = cited(state, claim)
      .map((p) => `${p.c}\n${data.titles[provisionOf(p.id)] ?? ""}\n${fullText(p)}`)
      .join("\n");
    const wrong = missingNumbers(claim.text, source);
    if (claim.verdict === "supported" && wrong.length) {
      claim.verdict = "partly";
      claim.reason = setup.number_reason[state.language].replace("{numbers}", wrong.join(", "));
    }
  });
}

function answerOf(state: State): Answer {
  const claims = state.claims.filter(shown);
  const sources = [...state.claims.flatMap((c) => c.sources), ...(claims.length ? state.facts : [])];
  return {
    question: state.question,
    language: state.language,
    status: claims.length ? "answered" : "not_found",
    claims,
    dropped: state.claims.filter((c) => !shown(c)),
    facts: claims.length ? state.facts : [],
    not_covered: state.notCovered,
    steps: state.steps,
    passages: Object.fromEntries(
      sources.flatMap((s) => {
        const p = passage(state, s.passage_id);
        return p ? [[p.id, fullText(p)]] : [];
      }),
    ),
    read: { passages: sent(state).length, provisions: provisionsRead(state) },
  };
}
