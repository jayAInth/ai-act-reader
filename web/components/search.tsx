"use client";

import Link from "next/link";
import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import {
  type Hit,
  KeywordSearch,
  type Lang,
  type SearchData,
  guessLanguage,
  highlight,
} from "@/lib/search";

const EXAMPLES: [Lang, string][] = [
  ["en", "What is a high-risk AI system?"],
  ["en", "general-purpose model copyright policy"],
  ["de", "Bußgeld bei verbotenen Praktiken"],
  ["de", "KI-Reallabor bis wann einrichten"],
];

type Found = { query: string; lang: Lang; hits: Hit[]; terms: Set<string> };

const engines = new Map<Lang, Promise<KeywordSearch>>();

function engine(lang: Lang): Promise<KeywordSearch> {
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

export function Search() {
  const [query, setQuery] = useState("");
  const [lang, setLang] = useState<Lang>("en");
  const [found, setFound] = useState<Found | null>(null);
  const [problem, setProblem] = useState("");
  const latest = useRef(0);

  const run = useCallback(async (text: string, language: Lang, remember: boolean) => {
    const query = text.trim();
    const turn = ++latest.current;
    setProblem("");
    if (remember) {
      const url = query ? `?${new URLSearchParams({ q: query, lang: language })}` : "/";
      window.history.pushState(null, "", url);
    }
    if (!query) {
      setFound(null);
      return;
    }
    try {
      const search = await engine(language);
      if (turn !== latest.current) return;
      setFound({
        query,
        lang: language,
        hits: search.search(query, 10),
        terms: new Set(search.terms(query)),
      });
    } catch {
      if (turn === latest.current) {
        setProblem("The text of the Act could not be loaded. Check your connection and search again.");
      }
    }
  }, []);

  useEffect(() => {
    const fromAddress = () => {
      const params = new URLSearchParams(window.location.search);
      const text = params.get("q") ?? "";
      const language = params.get("lang") === "de" ? "de" : "en";
      setQuery(text);
      setLang(language);
      void run(text, language, false);
    };
    fromAddress();
    window.addEventListener("popstate", fromAddress);
    return () => window.removeEventListener("popstate", fromAddress);
  }, [run]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const language = guessLanguage(query, lang);
    setLang(language);
    void run(query, language, true);
  };
  const choose = (language: Lang) => {
    setLang(language);
    if (found) void run(query, language, true);
  };
  const example = (language: Lang, text: string) => {
    setQuery(text);
    setLang(language);
    void run(text, language, true);
  };

  return (
    <>
      <form className="ask" onSubmit={submit}>
        <h1 className="title">
          <label htmlFor="q">What does the EU AI Act say about it?</label>
        </h1>
        <div className="field">
          <input
            id="q"
            name="q"
            type="text"
            enterKeyHint="search"
            autoComplete="off"
            maxLength={300}
            placeholder="A question, a term or an article number"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button type="submit">Search</button>
        </div>
        <div className="row">
          <fieldset className="toggle" style={{ margin: 0, padding: 0 }}>
            <legend className="skip">Language of the law text</legend>
            <button type="button" aria-pressed={lang === "en"} onClick={() => choose("en")}>
              English
            </button>
            <button type="button" aria-pressed={lang === "de"} onClick={() => choose("de")}>
              Deutsch
            </button>
          </fieldset>
          <p className="status" role="status">
            {problem ||
              (found
                ? found.hits.length
                  ? `${found.hits.length} best matches for "${found.query}"`
                  : `Nothing in the Act matches "${found.query}". Try the words a lawyer would use.`
                : "Keyword search, running in your browser. Nothing you type is sent anywhere.")}
          </p>
        </div>
        {!found && (
          <ul className="try" aria-label="Examples">
            {EXAMPLES.map(([language, text]) => (
              <li key={text} lang={language}>
                <button type="button" className="linkish" onClick={() => example(language, text)}>
                  {text}
                </button>
              </li>
            ))}
          </ul>
        )}
      </form>
      {found && (
        <ol className="results" lang={found.lang}>
          {found.hits.map((hit) => (
            <Result key={hit.provisionId} hit={hit} found={found} />
          ))}
        </ol>
      )}
    </>
  );
}

function Result({ hit, found }: { hit: Hit; found: Found }) {
  const { passage } = hit;
  const name = passage.c.split(/,|\(| Absatz/)[0]?.trim();
  const text = passage.x && passage.t.length < 200 ? `${passage.x} ${passage.t}` : passage.t;
  return (
    <li>
      <h2>
        <Link href={`/${found.lang}/${hit.provisionId}/#${passage.id}`} prefetch={false}>
          {name}
          {hit.title && ` - ${hit.title}`}
        </Link>
      </h2>
      <p className="snippet">
        {highlight(text, found.terms, found.lang).map((part, i) =>
          // The parts never change order, so the position is a stable key.
          part.hit ? <mark key={i}>{part.text}</mark> : part.text,
        )}
      </p>
      <p className="where">
        {passage.c} {passage.a && <span className="changed">Changed in 2026</span>}
      </p>
    </li>
  );
}
