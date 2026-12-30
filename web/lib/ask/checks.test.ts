import { describe, expect, it } from "vitest";
import { z } from "zod";
import de from "@/public/data/search-de.json";
import en from "@/public/data/search-en.json";
import cases from "../../../tests/fixtures/checks.json";
import { KeywordSearch, type Lang, type Passage, type SearchData } from "../search";
import { missingNumbers, quoteIn } from "./checks";
import { schemas } from "./schemas";
import exported from "./schemas.json";

const passages = { en: en.p as Passage[], de: de.p as Passage[] };
const search = {
  en: new KeywordSearch(en as SearchData, "en"),
  de: new KeywordSearch(de as SearchData, "de"),
};

describe("same checks as the Python version", () => {
  it.each(cases.quotes)("quote: $quote", ({ lang, passage, quote, found }) => {
    const p = passages[lang as Lang].find((x) => x.id === passage)!;
    expect(quoteIn(quote, [p.x, p.t].filter(Boolean).join("\n"))).toBe(found);
  });
  it.each(cases.numbers)("numbers: $claim", ({ claim, source, missing }) => {
    expect(missingNumbers(claim, source)).toEqual(missing);
  });
  it.each(cases.opened)("open $id ($lang)", (c) => {
    const found = search[c.lang as Lang].bestIn(c.id, c.query, 15);
    expect(found).toHaveLength(c.count);
    if (c.includes) expect(found.map((p) => p.id)).toContain(c.includes);
  });
});

describe("same answer format as the Python version", () => {
  const plain = (node: unknown, defs: Record<string, unknown> = {}): unknown => {
    if (Array.isArray(node)) return node.map((x) => plain(x, defs));
    if (typeof node !== "object" || node === null) return node;
    const o = node as Record<string, unknown>;
    const all = (o.$defs as Record<string, unknown>) ?? defs;
    if (typeof o.$ref === "string") return plain(all[o.$ref.split("/").at(-1)!], all);
    const skip = ["$defs", "$schema", "description", "default", "maximum", "minimum"];
    return Object.fromEntries(
      Object.entries(o)
        .filter(([key, value]) => !(skip.includes(key) && typeof value !== "object") && key !== "$defs")
        .map(([key, value]) => [
          key,
          key === "required" ? (value as string[]).toSorted() : plain(value, all),
        ]),
    );
  };
  it.each(Object.keys(schemas) as (keyof typeof schemas)[])("%s", (name) => {
    expect(plain(exported[name])).toEqual(plain(z.toJSONSchema(schemas[name])));
  });
});
