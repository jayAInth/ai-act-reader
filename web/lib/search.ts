// Keyword search, used in the browser and by the live answers on the server. Same steps as src/aiact/text.py and search.py;
// search.test.ts checks that both give the same ranking.

export type Lang = "en" | "de";
export const LANGS: Lang[] = ["en", "de"];
export type Passage = { id: string; c: string; x: string; t: string; a?: 1 };
export type SearchData = { titles: Record<string, string>; p: Passage[] };
export type Hit = { provisionId: string; title: string; passage: Passage; passages: Passage[] };

const K1 = 1.2;
const B = 0.75;
const RRF_K = 60;
const CANDIDATES = 50;
const RECITAL_WEIGHT = 0.8;

const TOKEN = /[\p{L}\p{N}]+/gu;
const FOLD: Record<string, string> = { ä: "a", ö: "o", ü: "u", ß: "ss", é: "e" };

const words = (text: string) => new Set(text.split(" "));
const STOPWORDS: Record<Lang, Set<string>> = {
  en: words(
    "a an and any are as at be been being but by can could did do does for from had has " +
      "have how i if in into is it its may me my no not of on or our shall she should so " +
      "some that the their them then there these they this those to under us was we were " +
      "what when where which who whom whose why will with would you your say says mean " +
      "means act regulation please",
  ),
  de: words(
    "aber als am an auch auf aus bei bin bis bitte da damit das dass dem den der des die " +
      "dies diese dieser dieses doch du durch ein eine einem einen einer eines er es fur " +
      "gibt habe haben hat ich ihr ihre im in ist ja jede jeder jedes kann kein keine man " +
      "mein mit mochte muss mussen nach nicht noch nur ob oder sein sich sie sind so soll " +
      "uber um und uns unser unsere unter vom von vor was welche welcher welches wenn wer " +
      "werden wie will wir wird wo zu zum zur laut gesetz verordnung sinne",
  ),
};

const ALIASES: Record<Lang, Map<string, string>> = {
  en: new Map([
    ["gpai", "general-purpose AI model"],
    ["llm", "general-purpose AI model"],
    ["llms", "general-purpose AI models"],
    ["fria", "fundamental rights impact assessment"],
    ["gdpr", "2016/679 protection of personal data"],
  ]),
  de: new Map([
    ["gpai", "KI-Modell mit allgemeinem Verwendungszweck"],
    ["llm", "KI-Modell mit allgemeinem Verwendungszweck"],
    ["llms", "KI-Modelle mit allgemeinem Verwendungszweck"],
    ["bussgeld", "Geldbuße"],
    ["bussgelder", "Geldbußen"],
    ["dsgvo", "2016/679 Schutz personenbezogener Daten"],
  ]),
};

const DE_ENDINGS = [
  ["ern", "em", "en", "er", "es", "e", "s", "n"],
  ["est", "en", "er", "st"],
];

export function fold(text: string): string {
  return text.toLowerCase().replace(/[äöüßé]/g, (c) => FOLD[c] ?? c);
}

export function stem(token: string, lang: Lang): string {
  if (/^\d+$/.test(token) || token.length < 4) return token;
  if (lang === "de") {
    for (const endings of DE_ENDINGS) {
      const ending = endings.find((e) => token.endsWith(e) && token.length - e.length >= 4);
      if (ending) token = token.slice(0, -ending.length);
    }
    return token;
  }
  if (token.endsWith("ies") && token.length > 4) token = `${token.slice(0, -3)}y`;
  else if (token.endsWith("s") && !/(ss|us|is)$/.test(token)) token = token.slice(0, -1);
  const ending = ["ing", "ed", "ly"].find(
    (e) => token.endsWith(e) && token.length - e.length >= 4,
  );
  if (ending) token = token.slice(0, -ending.length);
  if (token.endsWith("e") && token.length > 4) token = token.slice(0, -1);
  return token;
}

export function tokens(text: string, lang: Lang): string[] {
  const found = fold(text).match(TOKEN) ?? [];
  return found.filter((t) => !STOPWORDS[lang].has(t)).map((t) => stem(t, lang));
}

function queryTokens(text: string, lang: Lang): string[] {
  const found = fold(text).match(TOKEN) ?? [];
  return tokens(found.map((w) => ALIASES[lang].get(w) ?? w).join(" "), lang);
}

export function splitCompound(token: string, vocabulary: Set<string>): string[] {
  let best: string[] = [];
  let bestSize = 0;
  for (let i = 4; i < token.length - 3; i++) {
    let head = token.slice(0, i);
    const tail = token.slice(i);
    if (!vocabulary.has(tail)) continue;
    if (!vocabulary.has(head)) {
      head = head.endsWith("s") && head.length > 4 ? head.slice(0, -1) : "";
      if (!vocabulary.has(head)) continue;
    }
    const size = Math.min(head.length, tail.length);
    if (size > bestSize) [best, bestSize] = [[head, tail], size];
  }
  return best;
}

function expand(terms: string[], lang: Lang, vocabulary: Set<string>): string[] {
  return terms.flatMap((term) =>
    lang === "de" && term.length >= 8 ? [term, ...splitCompound(term, vocabulary)] : [term],
  );
}

const REFERENCE =
  /(?<![\p{L}\p{N}_])(article|artikel|art\.?|annex|anhang|recital|erwägungsgrund)\s*(\d+[a-z]?|[IVX]+)(?![\p{L}\p{N}_])/giu;

export function referenceId(word: string, number: string): string {
  const kind = word.toLowerCase();
  const digits = /^\d/.test(number);
  if (kind.startsWith("art")) return digits ? `art-${number.toLowerCase()}` : "";
  if (kind === "annex" || kind === "anhang") return digits ? "" : `anx-${number.toUpperCase()}`;
  return /^\d+$/.test(number) ? `rec-${number}` : "";
}

export function references(text: string): { id: string; start: number; end: number }[] {
  return [...text.matchAll(REFERENCE)].flatMap((m) => {
    const id = referenceId(m[1] ?? "", m[2] ?? "");
    return id ? [{ id, start: m.index, end: m.index + m[0].length }] : [];
  });
}

class Bm25 {
  private readonly postings = new Map<string, [number, number][]>();
  private readonly lengths: number[];
  private readonly average: number;

  constructor(docs: string[][]) {
    this.lengths = docs.map((d) => d.length);
    this.average = this.lengths.reduce((a, b) => a + b, 0) / docs.length;
    docs.forEach((doc, i) => {
      const counts = new Map<string, number>();
      for (const term of doc) counts.set(term, (counts.get(term) ?? 0) + 1);
      for (const [term, count] of counts) {
        const list = this.postings.get(term);
        if (list) list.push([i, count]);
        else this.postings.set(term, [[i, count]]);
      }
    });
  }

  scores(terms: string[]): Map<number, number> {
    const out = new Map<number, number>();
    for (const term of new Set(terms)) {
      const hits = this.postings.get(term) ?? [];
      const idf = Math.log(1 + (this.lengths.length - hits.length + 0.5) / (hits.length + 0.5));
      for (const [i, count] of hits) {
        const norm = K1 * (1 - B + (B * (this.lengths[i] ?? 0)) / this.average);
        out.set(i, (out.get(i) ?? 0) + (idf * count * (K1 + 1)) / (count + norm));
      }
    }
    return out;
  }
}

const top = <K>(scores: Map<K, number>, n: number): K[] =>
  [...scores.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, n)
    .map(([key]) => key);

export const provisionOf = (passageId: string) => passageId.split("-").slice(0, 2).join("-");

export class KeywordSearch {
  private readonly vocabulary: Set<string>;
  private readonly passages: Bm25;
  private readonly provisions: Bm25;
  private readonly ids: string[];

  constructor(
    private readonly data: SearchData,
    private readonly lang: Lang,
  ) {
    this.ids = Object.keys(data.titles);
    const titles = new Map(this.ids.map((id) => [id, tokens(data.titles[id] ?? "", lang)]));
    const whole = new Map(
      this.ids.map((id) => {
        const title = titles.get(id) ?? [];
        return [id, [...title, ...title, ...title]];
      }),
    );
    const raw = data.p.map((p) => {
      const title = titles.get(provisionOf(p.id)) ?? [];
      whole.get(provisionOf(p.id))?.push(...tokens(p.t, lang));
      return [...title, ...title, ...tokens(`${p.x} ${p.t}`, lang)];
    });
    this.vocabulary = new Set(raw.flat());
    this.passages = new Bm25(raw.map((doc) => expand(doc, lang, this.vocabulary)));
    this.provisions = new Bm25(
      [...whole.values()].map((doc) => expand(doc, lang, this.vocabulary)),
    );
  }

  terms(query: string): string[] {
    return expand(queryTokens(query, this.lang), this.lang, this.vocabulary);
  }

  search(query: string, limit = 10): Hit[] {
    const terms = this.terms(query);
    const byPassage = this.passages.scores(terms);
    const byProvision = new Map<string, number>();
    for (const [i, score] of byPassage) {
      const id = provisionOf(this.data.p[i]?.id ?? "");
      byProvision.set(id, Math.max(byProvision.get(id) ?? 0, score));
    }
    for (const [i, score] of this.provisions.scores(terms)) {
      const id = this.ids[i] ?? "";
      byProvision.set(id, (byProvision.get(id) ?? 0) + score);
    }
    // Rank fusion with a single ranking keeps its order; only recitals move down.
    const fused = new Map<string, number>();
    top(byProvision, CANDIDATES).forEach((id, rank) => {
      fused.set(id, (id.startsWith("rec-") ? RECITAL_WEIGHT : 1) / (RRF_K + rank + 1));
    });
    const named = new Set(references(query).map((r) => r.id));
    [...named]
      .filter((id) => id in this.data.titles)
      .forEach((id, n) => fused.set(id, 1 - n / 100));

    const best = new Map<string, Passage[]>();
    for (const i of top(byPassage, 4 * CANDIDATES)) {
      const passage = this.data.p[i];
      if (!passage) continue;
      const id = provisionOf(passage.id);
      best.set(id, [...(best.get(id) ?? []), passage]);
    }
    return top(fused, limit).flatMap((id) => {
      const passages = (best.get(id) ?? this.all(id)).slice(0, 3);
      const [passage] = passages;
      return passage
        ? [{ provisionId: id, title: this.data.titles[id] ?? "", passage, passages }]
        : [];
    });
  }

  /** All passages of one provision, in the order of the law. */
  all(id: string): Passage[] {
    return this.data.p.filter((p) => provisionOf(p.id) === id);
  }

  /** The same, but only the best ones if there are too many. */
  bestIn(id: string, query: string, limit: number): Passage[] {
    const own = [...this.data.p.keys()].filter((i) => provisionOf(this.data.p[i]?.id ?? "") === id);
    const scores = this.passages.scores(this.terms(query));
    const chosen =
      own.length > limit
        ? own
            .toSorted((a, b) => (scores.get(b) ?? 0) - (scores.get(a) ?? 0))
            .slice(0, limit)
            .toSorted((a, b) => a - b)
        : own;
    return chosen.flatMap((i) => this.data.p[i] ?? []);
  }

  /** The given passages, best match first. */
  ranked(ids: string[], query: string): string[] {
    const place = new Map(this.data.p.map((p, i) => [p.id, i]));
    const scores = this.passages.scores(this.terms(query));
    const score = (id: string) => scores.get(place.get(id) ?? -1) ?? 0;
    return ids.toSorted((a, b) => score(b) - score(a));
  }
}

/** Cut a text into plain and highlighted parts for a set of search terms. */
export function highlight(
  text: string,
  terms: Set<string>,
  lang: Lang,
): { text: string; hit: boolean }[] {
  const out: { text: string; hit: boolean }[] = [];
  let last = 0;
  for (const match of text.matchAll(TOKEN)) {
    const word = match[0];
    if (STOPWORDS[lang].has(fold(word)) || !terms.has(stem(fold(word), lang))) continue;
    const gap = text.slice(last, match.index);
    const previous = out.at(-1);
    // Mark "high-risk AI systems" as one stretch, not word by word.
    if (previous?.hit && /^[\s-]*$/.test(gap)) previous.text += gap + word;
    else {
      if (gap) out.push({ text: gap, hit: false });
      out.push({ text: word, hit: true });
    }
    last = match.index + word.length;
  }
  if (last < text.length) out.push({ text: text.slice(last), hit: false });
  return out;
}

export function guessLanguage(text: string, current: Lang): Lang {
  const found = text.toLowerCase().match(/\p{L}+/gu) ?? [];
  const german = words(
    "der die das und ist ein eine einen einer wie was welche welcher wann wer muss müssen " +
      "darf dürfen für von zu bei nicht wir ich gilt gibt nach im auf mit werden wird ab " +
      "den dem des sind kann ki",
  );
  const english = words(
    "the and is a an how what which when who must may for of to at not we i does do from " +
      "in on with will be are can our my have has ai",
  );
  let score = 2 * Number(/[äöüß]/.test(text.toLowerCase()));
  for (const word of found) score += Number(german.has(word)) - Number(english.has(word));
  return score > 0 ? "de" : score < 0 ? "en" : current;
}
