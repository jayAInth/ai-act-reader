import { expect, it } from "vitest";
import { examples } from "../answers";
import { titleOf } from "../contents";
import { asText, related, sourcesOf } from "./text";

const all = examples.answers.map((x) => x.answer);

it("numbers every cited passage once, and each has its text", () => {
  for (const answer of all) {
    const sources = sourcesOf(answer);
    expect(sources.map((s) => s.n)).toEqual(sources.map((_, i) => i + 1));
    expect(new Set(sources.map((s) => s.source.passage_id)).size).toBe(sources.length);
    const cited = new Set(answer.claims.flatMap((c) => c.sources.map((s) => s.passage_id)));
    for (const id of cited) expect(sources.map((s) => s.source.passage_id)).toContain(id);
    for (const s of sources) expect(answer.passages[s.source.passage_id]).toBeTruthy();
  }
});

it("suggests only questions about articles that the answer cites", () => {
  for (const answer of all) {
    const cited = new Set(answer.claims.flatMap((c) => c.sources.map((s) => s.provision_id.slice(4))));
    for (const question of related(answer)) {
      const [number] = /\d+[a-z]?/.exec(question) ?? [];
      expect(cited).toContain(number);
      expect(titleOf(`art-${number}`, "en")).toBeTruthy();
      expect(/^(Für|Welche)/.test(question)).toBe(answer.language === "de");
    }
  }
});

it("suggests nothing when nothing was found", () => {
  expect(related({ ...all[0]!, claims: [] })).toEqual([]);
});

it("copies what is not exact and what is missing", () => {
  const [answer] = all;
  const text = asText({ ...answer!, not_covered: "A price." }, "https://x.test", "27 July 2026");
  expect(text).toContain("Not covered by this answer: A price.");
  expect(text.match(/Not exact:/g)).toHaveLength(answer!.claims.filter((c) => c.verdict === "partly").length);
  expect(text).toContain("https://x.test/en/art-6/#");
});
