"use client";

import { useEffect, useState } from "react";
import { type Hit, KeywordSearch, type Lang, type SearchData, highlight } from "@/lib/search";

export type Found = { query: string; lang: Lang; hits: Hit[]; terms: Set<string> };

const engines = new Map<Lang, Promise<KeywordSearch>>();

/** Loads the text of the Act once per language, for searching inside the browser. */
export function engine(lang: Lang): Promise<KeywordSearch> {
  const known = engines.get(lang);
  if (known) return known;
  const loading = fetch(`/data/search-${lang}.json`)
    .then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json() as Promise<SearchData>;
    })
    .then((data) => new KeywordSearch(data, lang));
  engines.set(lang, loading);
  // Allow another try after a failed download.
  loading.catch(() => engines.delete(lang));
  return loading;
}

/** Articles that match the words, a moment after the last key press. */
export function useMatches(text: string, lang: Lang, limit = 6): { found?: Found; failed: boolean } {
  const [state, setState] = useState<{ found?: Found; failed: boolean }>({ failed: false });
  const query = text.trim();
  useEffect(() => {
    if (query.length < 3) {
      setState({ failed: false });
      return;
    }
    let current = true;
    const wait = setTimeout(async () => {
      try {
        const search = await engine(lang);
        if (!current) return;
        const terms = new Set(search.terms(query));
        setState({ failed: false, found: { query, lang, hits: search.search(query, limit), terms } });
      } catch {
        if (current) setState({ failed: true });
      }
    }, 150);
    return () => {
      current = false;
      clearTimeout(wait);
    };
  }, [query, lang, limit]);
  return state;
}

/** The passage with the searched words in bold. */
export function Snippet({ hit, found }: { hit: Hit; found: Found }) {
  const { passage } = hit;
  const text = passage.x && passage.t.length < 160 ? `${passage.x} ${passage.t}` : passage.t;
  return highlight(text, found.terms, found.lang).map((part, i) =>
    // The parts never change order, so the position is a stable key.
    part.hit ? <b key={i}>{part.text}</b> : part.text,
  );
}
