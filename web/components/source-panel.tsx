"use client";

import { ArrowLeft, ArrowUpRight, ChevronLeft, ChevronRight, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef } from "react";
import { linkTo, sourcesOf } from "@/lib/ask/text";
import type { Answer } from "@/lib/ask/types";
import { titleOf } from "@/lib/contents";
import { markQuotes } from "@/lib/quotes";
import { Marked } from "./answer";

type Props = {
  answer: Answer;
  /** The source shown in full, or none for the list. */
  open?: number;
  onOpen: (n?: number) => void;
  onClose: () => void;
};

/** Beside the thread on wide screens, over it on narrower ones, from below on phones. */
export function SourcePanel({ answer, open, onOpen, onClose }: Props) {
  const sources = sourcesOf(answer);
  const s = sources.find((x) => x.n === open);
  const head = useRef<HTMLHeadingElement>(null);
  const body = useRef<HTMLDivElement>(null);
  const lang = answer.language;
  useEffect(() => head.current?.focus({ preventScroll: true }), [answer]);
  useEffect(() => {
    // Bring the quoted words into view inside the panel.
    const box = body.current;
    const mark = box?.querySelector("mark");
    if (box) box.scrollTop = mark ? Math.max(0, mark.offsetTop - 140) : 0;
  }, [open]);
  useEffect(() => {
    const press = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", press);
    return () => window.removeEventListener("keydown", press);
  }, [onClose]);
  const notes = s
    ? answer.claims.filter((c) => c.verdict === "partly" && c.sources.some((x) => x.passage_id === s.source.passage_id))
    : [];
  return (
    <>
      <div className="scrim panel-scrim" onClick={onClose} />
      <aside className="panel" aria-label="Sources">
        <header>
          {s && (
            <button type="button" className="icon" aria-label="All sources" title="All sources" onClick={() => onOpen()}>
              <ArrowLeft />
            </button>
          )}
          <h2 ref={head} tabIndex={-1}>
            {s ? `Source ${s.n} of ${sources.length}` : `${sources.length} sources`}
          </h2>
          {s && (
            <>
              <button type="button" className="icon" aria-label="Previous source" disabled={s.n === 1} onClick={() => onOpen(s.n - 1)}>
                <ChevronLeft />
              </button>
              <button type="button" className="icon" aria-label="Next source" disabled={s.n === sources.length} onClick={() => onOpen(s.n + 1)}>
                <ChevronRight />
              </button>
            </>
          )}
          <button type="button" className="icon" aria-label="Close sources" onClick={onClose}>
            <X />
          </button>
        </header>
        {/* A long passage scrolls, so it must be reachable by keyboard. */}
        <div className="panel-body" ref={body} tabIndex={0} role="region" aria-label={s ? s.source.citation : "All sources"}>
          {s ? (
            <>
              <h3 lang={lang}>{s.source.citation}</h3>
              <p className="soft" lang={lang}>
                {titleOf(s.source.provision_id, lang)}
              </p>
              {notes.map((c, n) => (
                <p className="gap warn" key={n}>
                  <span>
                    <b>Not exact:</b> <span lang={lang}>{c.reason}</span>
                  </span>
                </p>
              ))}
              <div lang={lang} className="passage">
                {lines(markQuotes(answer.passages[s.source.passage_id] ?? "", s.quotes)).map((parts, n) => (
                  <Marked key={n} parts={parts} />
                ))}
              </div>
            </>
          ) : (
            <ul className="all">
              {sources.map((x) => (
                <li key={x.n}>
                  <button type="button" onClick={() => onOpen(x.n)}>
                    <i>{x.n}</i>
                    <span lang={lang}>
                      <b>{x.source.citation}</b>
                      <small>{titleOf(x.source.provision_id, lang)}</small>
                      <Marked parts={[{ text: x.quotes[0] ?? answer.passages[x.source.passage_id] ?? "", hit: false }]} />
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
        {s && (
          <footer>
            <Link className="button" href={linkTo(answer, s.source)} onClick={rememberWay}>
              Open in the Act <ArrowUpRight aria-hidden="true" />
            </Link>
          </footer>
        )}
      </aside>
    </>
  );
}

type Part = { text: string; hit: boolean };
/** One list of parts per line, so that points of the law stand under each other. */
function lines(parts: Part[]): Part[][] {
  const out: Part[][] = [[]];
  for (const part of parts) {
    part.text.split("\n").forEach((text, n) => {
      if (n) out.push([]);
      if (text) out.at(-1)!.push({ text, hit: part.hit });
    });
  }
  return out;
}

/** The reader offers the way back to this page. */
function rememberWay() {
  try {
    sessionStorage.setItem("aiact:back", window.location.pathname + window.location.search);
  } catch {
    // The browser's own back button still works.
  }
}
