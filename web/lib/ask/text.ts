import { nameOf } from "@/lib/contents";
import { markQuotes } from "@/lib/quotes";
import type { Answer, Claim, Previous, Source } from "./types";

type Part = { text: string; hit: boolean };
const AROUND = 110;
const SHORT = 380;

/** Sources of a claim, one entry per passage. */
export function byPassage(claim: Claim): { source: Source; quotes: string[] }[] {
  const out = new Map<string, { source: Source; quotes: string[] }>();
  for (const s of claim.sources) {
    const known = out.get(s.passage_id);
    if (known) known.quotes.push(s.quote);
    else out.set(s.passage_id, { source: s, quotes: [s.quote] });
  }
  return [...out.values()];
}

/** The part of a passage around the quoted words. `cut` says that something was left out. */
export function excerpt(text: string, quotes: string[]): { parts: Part[]; cut: boolean } {
  const parts = markQuotes(text, quotes);
  if (text.length <= SHORT || !parts.some((p) => p.hit)) return { parts, cut: false };
  const first = parts.findIndex((p) => p.hit);
  const last = parts.findLastIndex((p) => p.hit);
  const lead = parts.slice(0, first).map((p) => p.text).join("");
  const tail = parts.slice(last + 1).map((p) => p.text).join("");
  const before = lead.length > AROUND ? `… ${lead.slice(-AROUND).replace(/^\S*\s/, "")}` : lead;
  const after = tail.length > AROUND ? `${tail.slice(0, AROUND).replace(/\s\S*$/, "")} …` : tail;
  return {
    parts: [
      { text: before, hit: false },
      ...parts.slice(first, last + 1),
      { text: after, hit: false },
    ].filter((p) => p.text),
    cut: before !== lead || after !== tail,
  };
}

export const linkTo = (answer: Answer, source: { provision_id: string; passage_id: string }) =>
  `/${answer.language}/${source.provision_id}/#${source.passage_id}`;

export type Numbered = { n: number; source: { passage_id: string; provision_id: string; citation: string }; quotes: string[] };

/** Every cited passage once, numbered in the order the answer uses them. */
export function sourcesOf(answer: Answer): Numbered[] {
  const out = new Map<string, Numbered>();
  const add = (source: Numbered["source"], quotes: string[]) => {
    const known = out.get(source.passage_id);
    if (known) known.quotes.push(...quotes);
    else out.set(source.passage_id, { n: out.size + 1, source, quotes: [...quotes] });
  };
  for (const claim of answer.claims) for (const s of claim.sources) add(s, [s.quote]);
  for (const fact of answer.facts) add(fact, []);
  return [...out.values()];
}

/** One sentence that says how the check went. */
export function summary(answer: Answer): string {
  const n = answer.claims.length;
  const inexact = answer.claims.filter((c) => c.verdict === "partly").length;
  const all = `${n} ${n === 1 ? "statement" : "statements"} checked against the law text`;
  return inexact ? `${all}, ${inexact} not exact` : all;
}

/**
 * Questions to go on with. They follow a fixed pattern and only name articles that the answer
 * cites, so nothing in them is invented.
 */
export function related(answer: Answer): string[] {
  const en = answer.language === "en";
  const cited = [...new Set(answer.claims.flatMap((c) => c.sources.map((s) => s.provision_id)))]
    .filter((id) => id.startsWith("art-") && id !== "art-113")
    .map((id) => nameOf(id, answer.language));
  const [a, b = a] = cited;
  if (!a || !b) return [];
  return en
    ? [`Who does ${a} apply to?`, `What exceptions does ${b} name?`, `What are the fines for breaking ${a}?`]
    : [`Für wen gilt ${a}?`, `Welche Ausnahmen nennt ${b}?`, `Welche Geldbußen drohen bei Verstößen gegen ${a}?`];
}

/** The answer as plain text, with a link for every citation. */
export function asText(answer: Answer, origin: string, version: string): string {
  const out = [answer.question, ""];
  if (answer.status === "not_found") out.push("The Act does not answer this.");
  if (answer.not_covered) out.push(`Not covered by this answer: ${answer.not_covered}`, "");
  answer.claims.forEach((claim, n) => {
    out.push(`${n + 1}. ${claim.text}`);
    if (claim.verdict === "partly") out.push(`   Not exact: ${claim.reason}`);
    for (const { source, quotes } of byPassage(claim)) {
      out.push(`   ${source.citation}: ${quotes.map((q) => `"${q}"`).join(" … ")}`);
      out.push(`   ${origin}${linkTo(answer, source)}`);
    }
    out.push("");
  });
  if (answer.facts.length) {
    out.push("What decides your case:", ...answer.facts.map((f) => `- ${f.question} (${f.citation})`), "");
  }
  out.push(`Written by AI from the EU AI Act, text of ${version}. Not legal advice.`);
  return out.join("\n");
}

/** What a follow-up question may know about the last answer. */
export function asPrevious(answer: Answer): Previous {
  const text = answer.claims.map((c) => c.text).join(" ") || `Not found in the Act. ${answer.not_covered}`;
  return {
    question: answer.question,
    answer: text.slice(0, 2_000),
    passageIds: [...new Set(answer.claims.flatMap((c) => c.sources.map((s) => s.passage_id)))].slice(0, 12),
  };
}
