import { expect, it } from "vitest";
import { appliesFrom } from "./dates";
import { LANGS, provision, provisions } from "./law";

const of = (id: string) => appliesFrom(provision("en", id)!, "en");

it.each([
  ["art-4", "Applies from 2 February 2025"],
  ["art-26", "Applies from 2 December 2027 (high-risk under Annex III) or 2 August 2028 (under Annex I)"],
  ["art-31", "Applies from 2 August 2025"],
  ["art-43", "Applies from 2 August 2026"],
  ["art-50", "Applies from 2 August 2026"],
  ["art-53", "Applies from 2 August 2025"],
  ["art-78", "Applies from 2 August 2025"],
  ["art-99", "Applies from 2 August 2025"],
  ["art-101", "Applies from 2 August 2026"],
  ["art-105", "Applies from 27 July 2026"],
  ["anx-III", undefined],
  ["rec-1", undefined],
])("%s: %s", (id, text) => expect(of(id)).toBe(text));

it("names the exceptions inside Articles 5 and 6", () => {
  expect(of("art-5")).toContain("1a and 1b: from 2 December 2026");
  expect(of("art-6")).toContain("Paragraph 5: from 2 August 2026");
});

it.each(LANGS)("uses only dates that stand in Article 113 (%s)", (lang) => {
  const text = provision(lang, "art-113")!.units.flatMap((u) => u.lines.map((l) => l.text)).join(" ").replace(/\u00a0/g, " ");
  const used = provisions(lang).flatMap((p) => appliesFrom(p, lang)?.match(/\d{1,2}\.? \p{L}+ \d{4}/gu) ?? []);
  expect([...new Set(used)].filter((date) => !text.includes(date))).toEqual([]);
});
