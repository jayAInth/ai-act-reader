import type { Lang } from "@/lib/search";

export type Verdict = "supported" | "partly" | "unsupported" | "quote_not_found" | "unknown_source";
export type Source = { passage_id: string; provision_id: string; citation: string; quote: string };
export type Claim = { text: string; sources: Source[]; verdict: Verdict; reason: string };
export type Fact = { question: string; passage_id: string; provision_id: string; citation: string };

/** What the visitor sees. Same field names as the Python `Answer`. */
export type Answer = {
  question: string;
  language: Lang;
  status: "answered" | "not_found";
  claims: Claim[];
  dropped: Claim[];
  facts: Fact[];
  not_covered: string;
  steps: string[];
  /** Full text of every cited passage, by id. */
  passages: Record<string, string>;
  /** How many passages were read, and from how many articles, annexes and recitals. */
  read: { passages: number; provisions: number };
};

export type Previous = { question: string; answer: string; passageIds: string[] };
export type AskInput = { question: string; language: Lang; previous?: Previous };

/** One request does one step. `token` starts the next one, `next` names it. */
export type Turn =
  | { answer: Answer }
  | {
      token: string;
      next: { id: string; label: string };
      /** Ids of the articles, annexes and recitals that were opened so far. */
      reading: string[];
    };
