import { expect, it } from "vitest";
import { answers, citedPassages, run } from "./answers";
import { markQuotes } from "./quotes";

const hits = (text: string, quote: string) =>
  markQuotes(text, [quote])
    .filter((p) => p.hit)
    .map((p) => p.text);

it("marks a quote despite other quotation marks and spacing", () => {
  expect(hits("The ‘AI system’\nis safe.", "'AI system' is safe")).toEqual([
    "‘AI system’\nis safe",
  ]);
});

it("marks a quote that skips a list marker in two pieces", () => {
  const text = "conditions are fulfilled:\n(a) the AI system is intended for use";
  expect(hits(text, "conditions are fulfilled: the AI system is intended")).toEqual([
    "conditions are fulfilled:",
    "the AI system is intended",
  ]);
});

it("marks nothing for words that are not there", () => {
  expect(hits("Fines of up to EUR 35 000 000.", "imprisonment of up to five years")).toEqual([]);
});

it("finds every recorded quote in its passage", () => {
  const passages = citedPassages();
  for (const answer of answers) {
    for (const source of answer.claims.flatMap((c) => c.sources)) {
      const text = passages[`${answer.language}:${source.passage_id}`] ?? "";
      expect(hits(text, source.quote).length, source.quote).toBeGreaterThan(0);
    }
  }
});

it("still matches what the evaluation page says in words", () => {
  // If this fails after a new run, rewrite the paragraphs in app/evaluation/page.tsx.
  expect(run.date).toBe("2026-12-30");
  expect(run.summary.unanswerable_abstained).toBe("5/7");
  expect(Object.keys(run.summary.review_of_supported_claims).sort()).toEqual([
    "partly",
    "supported",
  ]);
});
