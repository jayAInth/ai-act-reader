// The checks that need no model. Same rules as src/aiact/agent.py;
// tests/fixtures/checks.json tests both.
import setup from "@/data/agent.json";

function normalise(text: string): string {
  return text
    .replace(/[‘’‚‛'`´“”„‟«»"]/g, "'")
    .replace(/[‐‑‒–—]/g, "-")
    .replace(/\s+/g, " ")
    .replace(/^[ .,;:']+|[ .,;:']+$/g, "")
    .toLowerCase();
}

/** True if the quote is really in the passage, ignoring list markers and typography. */
export function quoteIn(quote: string, passage: string): boolean {
  const wanted = normalise(quote);
  if (wanted.length < setup.limits.min_quote_chars) return false;
  const lines = passage.split("\n");
  const bare = lines.map((line) => line.replace(/^\(?[0-9a-zA-Z.]{1,5}[.)] /, ""));
  return [lines, bare].some((text) => normalise(text.join(" ")).includes(wanted));
}

// "Article 26(5) and 27", "point 4(a)", "Absatz 1": places, not facts
const NAMED =
  /(?<![\p{L}\p{N}_])(?:articles?|artikeln?|art\.|annex(?:es)?|anhang|anhänge|recitals?|erwägungsgr\p{L}+|paragraphs?|absatz|absätze|points?|nummern?|sections?|abschnitt|chapters?|kapitel|regulation|verordnung|directive|richtlinie)\s*(?:\(EU\)\s*)?\(?[0-9][\p{L}\p{N}_/.]*\)?(?:\([\p{L}\p{N}_]+\))*(?:\s*(?:,|and|or|und|oder|to|bis)\s*[0-9]+[\p{L}\p{N}_]?(?:\([\p{L}\p{N}_]+\))+)*/giu;
const NUMBER =
  /([0-9]{1,3}(?:[ \u00a0\u202f.,][0-9]{3})+(?![0-9])|[0-9]+(?:[.,][0-9]+)?)(\s*(?:million|mio|billion|milliarde))?/gi;
const SUPERSCRIPT = "⁰¹²³⁴⁵⁶⁷⁸⁹";
const WORDS = [
  "one two three four five six seven eight nine ten eleven twelve".split(" "),
  "ein zwei drei vier fünf sechs sieben acht neun zehn elf zwölf".split(" "),
];
const ONE = ["eine", "einem", "einen", "einer", "eines"];

/** Every amount in a text with the way it is written there. */
function numbers(raw: string): Map<number, string> {
  const text = raw
    .replace(
      /([0-9])([⁰¹²³⁴-⁹]+)/g,
      (_, digit: string, power: string) =>
        `${digit}^${[...power].map((c) => SUPERSCRIPT.indexOf(c)).join("")}`,
    )
    .replace(/\b([0-9]{1,2})\.([0-9]{1,2})\.([0-9]{4})\b/g, "$1 / $3");
  const out = new Map<number, string>();
  for (const [, number = "", scale = ""] of text.matchAll(NUMBER)) {
    const grouped = /^[0-9]{1,3}(?:[^0-9][0-9]{3})+$/.test(number);
    const unit = scale.trim().toLowerCase();
    const value =
      Number(grouped ? number.replace(/[^0-9]/g, "") : number.replace(",", ".")) *
      (unit === "" ? 1 : unit === "million" || unit === "mio" ? 1e6 : 1e9);
    if (!out.has(value)) out.set(value, (number + scale).trim());
  }
  return out;
}

/** Numbers in a claim that its source does not contain. Names of articles do not count. */
export function missingNumbers(claim: string, source: string): string[] {
  const known = new Set(numbers(source).keys());
  const found = new Set(source.toLowerCase().match(/\p{L}+/gu) ?? []);
  for (const words of WORDS) {
    words.forEach((word, n) => {
      if (found.has(word)) known.add(n + 1);
    });
  }
  if (ONE.some((word) => found.has(word))) known.add(1);
  return [...numbers(claim.replace(NAMED, " "))]
    .filter(([value]) => !known.has(value))
    .map(([, text]) => text);
}
