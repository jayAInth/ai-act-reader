import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
import { LANGS, anchors, contents, provision, provisions } from "./law";
import type { SearchData } from "./search";

it.each(LANGS)("every search result has a place to land in the reader (%s)", (lang) => {
  const file = new URL(`../public/data/search-${lang}.json`, import.meta.url);
  const data = JSON.parse(readFileSync(file, "utf-8")) as SearchData;
  const places = new Set(
    provisions(lang).flatMap((p) => p.units.flatMap((u) => [u.id, ...anchors(u)])),
  );
  expect(data.p.map((p) => p.id).filter((id) => !places.has(id))).toEqual([]);
});

it("lists every provision once in the contents", () => {
  const ids = contents("en").flatMap((g) => g.items.map((x) => x.id));
  expect(ids).toHaveLength(119 + 14 + 180);
  expect(new Set(ids).size).toBe(ids.length);
});

it("has the same provisions in both languages", () => {
  for (const p of provisions("en")) expect(provision("de", p.id)?.units.length).toBe(p.units.length);
});
