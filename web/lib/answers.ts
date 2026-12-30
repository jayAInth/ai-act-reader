import recorded from "@/data/answers.json";
import examplesFile from "@/data/examples.json";
import de from "@/public/data/search-de.json";
import en from "@/public/data/search-en.json";
import type { Answer } from "./ask/types";
import type { Lang, Passage } from "./search";

export type Example = { slug: string; answer: Answer };

/** Finished answers of the live website, saved with their date and model. */
export const examples = examplesFile as unknown as { date: string; model: string; answers: Example[] };

export const run = recorded;

const byId = {
  en: new Map((en.p as Passage[]).map((p) => [p.id, p])),
  de: new Map((de.p as Passage[]).map((p) => [p.id, p])),
};

/** The answers of the evaluation run. They were made by the Python version, before it wrote
 * down what decides a case, what was not found and how much it had read. */
export const answers = recorded.rows.map(({ answer }): Answer => {
  const all = [...answer.claims, ...answer.dropped] as Answer["claims"];
  const lang = answer.language as Lang;
  return {
    ...(answer as unknown as Answer),
    facts: [],
    not_covered: "",
    read: { passages: 0, provisions: 0 },
    passages: Object.fromEntries(
      all.flatMap((c) =>
        c.sources.flatMap((s) => {
          const p = byId[lang].get(s.passage_id);
          return p ? [[p.id, p.x ? `${p.x}\n${p.t}` : p.t]] : [];
        }),
      ),
    ),
  };
});
