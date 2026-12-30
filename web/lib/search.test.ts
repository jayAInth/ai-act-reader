import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import expected from "./parity.json";
import {
  KeywordSearch,
  type Lang,
  type SearchData,
  guessLanguage,
  highlight,
  references,
  splitCompound,
} from "./search";

const load = (lang: Lang) =>
  new KeywordSearch(
    JSON.parse(
      readFileSync(new URL(`../public/data/search-${lang}.json`, import.meta.url), "utf-8"),
    ) as SearchData,
    lang,
  );
const engines = { en: load("en"), de: load("de") };

describe("same ranking as the Python search", () => {
  it.each(expected)("$query", ({ lang, query, ids }) => {
    const found = engines[lang as Lang].search(query, 10);
    expect(found.map((h) => [h.provisionId, ...h.passages.map((p) => p.id)])).toEqual(ids);
  });
});

describe("search", () => {
  it("puts a named provision first and ignores one that does not exist", () => {
    expect(engines.de.search("Was steht in Anhang IV?")[0]?.provisionId).toBe("anx-IV");
    const ids = engines.en.search("Article 200 providers").map((h) => h.provisionId);
    expect(ids).not.toContain("art-200");
  });

  it.each(["", "  ", "???", "zzzzqqq", "constructor", "__proto__"])("copes with %j", (query) => {
    expect(engines.en.search(query)).toEqual([]);
  });

  it("splits compounds only into known words", () => {
    expect(splitCompound("arbeitsplatz", new Set(["arbeit", "platz"]))).toEqual([
      "arbeit",
      "platz",
    ]);
    expect(splitCompound("arbeitsplatz", new Set(["platz"]))).toEqual([]);
  });
});

it("highlights words with the same stem and keeps the text intact", () => {
  const parts = highlight("Die Geldbußen sind hoch.", new Set(["geldbuss"]), "de");
  expect(parts.filter((p) => p.hit).map((p) => p.text)).toEqual(["Geldbußen"]);
  expect(parts.map((p) => p.text).join("")).toBe("Die Geldbußen sind hoch.");
});

it("marks neighbouring words as one stretch", () => {
  const parts = highlight("A high-risk AI system.", new Set(["high", "risk", "ai", "system"]), "en");
  expect(parts.filter((p) => p.hit).map((p) => p.text)).toEqual(["high-risk AI system"]);
});

it("finds references with their place in the text", () => {
  const text = "See Article 6(2) and Annex III.";
  expect(references(text).map((r) => [r.id, text.slice(r.start, r.end)])).toEqual([
    ["art-6", "Article 6"],
    ["anx-III", "Annex III"],
  ]);
});

it("guesses the language and keeps the current one when unsure", () => {
  expect(guessLanguage("Wie hoch sind die Strafen", "en")).toBe("de");
  expect(guessLanguage("What is a deployer", "de")).toBe("en");
  expect(guessLanguage("Deepfake", "de")).toBe("de");
});
