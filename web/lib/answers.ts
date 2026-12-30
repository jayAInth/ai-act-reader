import data from "@/data/answers.json";
import de from "@/public/data/search-de.json";
import en from "@/public/data/search-en.json";
import type { Lang, Passage } from "./search";

export type Source = { passage_id: string; provision_id: string; citation: string; quote: string };
export type Claim = { text: string; sources: Source[]; verdict: string; reason: string };
export type Answer = {
  question: string;
  language: Lang;
  status: "answered" | "not_found";
  claims: Claim[];
  dropped: Claim[];
  steps: string[];
  model_calls: number;
};

export const run = data;
export const answers = data.rows.map((r) => r.answer) as Answer[];

const byId = {
  en: new Map((en.p as Passage[]).map((p) => [p.id, p])),
  de: new Map((de.p as Passage[]).map((p) => [p.id, p])),
};

/** The cited passages, keyed by language and id, for showing quotes in their context. */
export function citedPassages(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const answer of answers) {
    for (const claim of [...answer.claims, ...answer.dropped]) {
      for (const source of claim.sources) {
        const passage = byId[answer.language].get(source.passage_id);
        if (passage) {
          out[`${answer.language}:${passage.id}`] = [passage.x, passage.t]
            .filter(Boolean)
            .join("\n");
        }
      }
    }
  }
  return out;
}
