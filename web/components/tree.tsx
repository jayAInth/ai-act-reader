"use client";

import { ChevronRight, ListTree, Search, X } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { contents, nameOf } from "@/lib/contents";
import type { Lang } from "@/lib/search";
import { Snippet, useMatches } from "./search";

const TEXT = {
  en: { search: "Search the Act", none: "No article contains these words.", contents: "Contents", overview: "Overview", close: "Close contents" },
  de: { search: "Verordnung durchsuchen", none: "Kein Artikel enthält diese Wörter.", contents: "Inhalt", overview: "Übersicht", close: "Inhalt schließen" },
};

/** Chapters and articles with a search on top. Beside the text, or over it on small screens. */
export function Tree({ lang }: { lang: Lang }) {
  const { id } = useParams<{ id?: string }>();
  const [query, setQuery] = useState("");
  const [out, setOut] = useState(false);
  const { found, failed } = useMatches(query, lang, 12);
  const list = useRef<HTMLDivElement>(null);
  const text = TEXT[lang];

  useEffect(() => {
    setOut(false);
    const box = list.current;
    const item = box?.querySelector<HTMLElement>("[aria-current]");
    if (box && item) box.scrollTop = item.offsetTop - box.clientHeight / 3;
  }, [id]);
  useEffect(() => {
    const press = (e: KeyboardEvent) => e.key === "Escape" && setOut(false);
    window.addEventListener("keydown", press);
    return () => window.removeEventListener("keydown", press);
  }, []);
  return (
    <>
      <button type="button" className="tree-open" aria-expanded={out} onClick={() => setOut(true)}>
        <ListTree aria-hidden="true" /> {text.contents}
      </button>
      {out && <div className="scrim" onClick={() => setOut(false)} />}
      <aside className={out ? "tree out" : "tree"} aria-label={text.contents} lang={lang}>
        <div className="find">
          <Search aria-hidden="true" />
          <input
            type="search"
            aria-label={text.search}
            placeholder={text.search}
            value={query}
            data-shortcut=""
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") setQuery("");
            }}
          />
          <kbd aria-hidden="true">⌘K</kbd>
          <button type="button" className="icon tree-shut" aria-label={text.close} onClick={() => setOut(false)}>
            <X />
          </button>
        </div>
        <div className="tree-body" ref={list}>
          {failed && <p>The text could not be loaded. Check your connection.</p>}
          {found ? (
            <ul className="hits">
              {!found.hits.length && <li className="soft">{text.none}</li>}
              {found.hits.map((hit) => (
                <li key={hit.provisionId}>
                  <Link href={`/${lang}/${hit.provisionId}/#${hit.passage.id}`} prefetch={false} onClick={() => setOut(false)}>
                    <b>{nameOf(hit.provisionId, lang)}</b> {hit.title}
                    <small>
                      <Snippet hit={hit} found={found} />
                    </small>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            contents(lang).map((group) => (
              <Chapter key={`${group.key}-${group.items.some((x) => x.id === id)}`} group={group} lang={lang} id={id} />
            ))
          )}
        </div>
      </aside>
    </>
  );
}

type ChapterProps = { group: ReturnType<typeof contents>[number]; lang: Lang; id?: string };
function Chapter({ group, lang, id }: ChapterProps) {
  // Closed chapters are not written into the page: the list would be repeated on 626 pages.
  const [open, setOpen] = useState(group.items.some((x) => x.id === id));
  return (
    <section>
      <button type="button" className="chapter" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span>
          <small>
            {group.name} <span>{group.range}</span>
          </small>
          {group.title}
        </span>
        <ChevronRight aria-hidden="true" />
      </button>
      {open && (
        <ul className={group.key === "rec" ? "numbers" : undefined}>
          {group.items.map((x) => (
            <li key={x.id}>
              <Link href={`/${lang}/${x.id}/`} prefetch={false} aria-current={x.id === id ? "page" : undefined}>
                {group.key === "rec" ? (
                  <span aria-label={x.name}>{x.id.slice(4)}</span>
                ) : (
                  <>
                    <b>{x.id.slice(4)}</b> <span>{x.title}</span>
                  </>
                )}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
