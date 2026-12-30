"use client";

import { AlertCircle, ChevronRight, CornerDownRight, Info } from "lucide-react";
import { Fragment, type ReactNode, useEffect, useId, useRef, useState } from "react";
import { type Numbered, excerpt, related, sourcesOf, summary } from "@/lib/ask/text";
import type { Answer, Claim } from "@/lib/ask/types";
import { nameOf, titleOf } from "@/lib/contents";
import type { Lang } from "@/lib/search";

type Tip = { at: DOMRect; body: ReactNode };
type Props = {
  answer: Answer;
  version: string;
  origin?: string;
  /** Opens the source panel. Without a number it lists all sources. */
  onSource: (n?: number) => void;
  /** Level of the headings inside the answer. */
  sub?: "h2" | "h3";
};

/** An answer as running text with numbered sources, the way a search assistant shows it. */
export function AnswerText({ answer, version, origin = "Written by AI", onSource, sub: Sub = "h2" }: Props) {
  const [tip, setTip] = useState<Tip>();
  const tipId = useId();
  const sources = sourcesOf(answer);
  const numberOf = new Map(sources.map((s) => [s.source.passage_id, s]));
  const { language: lang } = answer;
  useEffect(() => {
    if (!tip) return;
    const close = () => setTip(undefined);
    const press = (e: KeyboardEvent) => e.key === "Escape" && close();
    window.addEventListener("scroll", close, { passive: true });
    window.addEventListener("keydown", press);
    return () => {
      window.removeEventListener("scroll", close);
      window.removeEventListener("keydown", press);
    };
  }, [tip]);
  const show = (element: HTMLElement, body: ReactNode) =>
    setTip({ at: element.getBoundingClientRect(), body });
  const hover = (body: ReactNode) => ({
    // Touch opens the panel at once, so the small window is only for mouse and keyboard.
    onPointerEnter: (e: React.PointerEvent<HTMLElement>) =>
      e.pointerType === "mouse" && show(e.currentTarget, body),
    onPointerLeave: () => setTip(undefined),
    onFocus: (e: React.FocusEvent<HTMLElement>) =>
      e.currentTarget.matches(":focus-visible") && show(e.currentTarget, body),
    onBlur: () => setTip(undefined),
    "aria-describedby": tip?.body === body ? tipId : undefined,
  });

  const chips = (ids: string[]) =>
    [...new Set(ids)].flatMap((id) => {
      const s = numberOf.get(id);
      return s ? [<Chip key={id} s={s} answer={answer} hover={hover} onOpen={() => onSource(s.n)} />] : [];
    });
  const sentence = (claim: Claim) => (
    <>
      <span lang={lang}>{claim.text}</span>
      {"\u2060"}
      {claim.verdict === "partly" && (
        <Inexact reason={claim.reason} lang={lang} hover={hover} onOpen={() => onSource(numberOf.get(claim.sources[0]?.passage_id ?? "")?.n)} />
      )}
      {chips(claim.sources.map((s) => s.passage_id))}
    </>
  );
  // The direct answer stands first. Many further points read better as a list.
  const [first, ...rest] = answer.claims;
  return (
    <div className="answer">
      {answer.status === "not_found" && (
        <>
          <p className="lead">The Act does not answer this.</p>
          {answer.not_covered && <p lang={lang}>{answer.not_covered}</p>}
          <p className="soft">
            {answer.read.passages > 0 && `${answer.read.passages} passages were read. `}A search can miss
            something. The articles above are the closest. You can also try the words the law would use.
          </p>
        </>
      )}
      {answer.status === "answered" && answer.not_covered && (
        <p className="gap">
          <Info aria-hidden="true" />
          <span>
            <b>Not covered:</b> <span lang={lang}>{answer.not_covered}</span>
          </span>
        </p>
      )}
      {first && <p>{sentence(first)}</p>}
      {rest.length >= 3 ? (
        <ul>
          {rest.map((claim, n) => (
            <li key={n}>{sentence(claim)}</li>
          ))}
        </ul>
      ) : (
        rest.map((claim, n) => <p key={n}>{sentence(claim)}</p>)
      )}
      {answer.facts.length > 0 && (
        <>
          <Sub className="sub">What decides your case</Sub>
          <ul>
            {answer.facts.map((fact) => (
              <li key={fact.question}>
                <span lang={lang}>{fact.question}</span>
                {"\u2060"}
                {chips([fact.passage_id])}
              </li>
            ))}
          </ul>
        </>
      )}
      <details className="made">
        <summary>
          <ChevronRight aria-hidden="true" />
          {answer.claims.length > 0 ? `${summary(answer)}` : "How this was answered"}
        </summary>
        {answer.dropped.length > 0 && (
          <>
            <p className="mini">Left out, because the law text does not support it</p>
            <ul>
              {answer.dropped.map((claim, n) => (
                <li key={n}>
                  <span lang={lang}>{claim.text}</span>{" "}
                  <span className="soft">{REASONS[claim.verdict] ?? <span lang={lang}>{claim.reason}</span>}</span>
                </li>
              ))}
            </ul>
          </>
        )}
        <p className="mini">Steps</p>
        <ol>
          {answer.steps.map((step, n) => (
            <li key={n}>{step}</li>
          ))}
        </ol>
      </details>
      <p className="legal">
        {origin} from the law text of {version}. Not legal advice.
      </p>
      {tip && <Popover id={tipId} tip={tip} />}
    </div>
  );
}

const REASONS: Record<string, string> = {
  quote_not_found: "The quoted words are not in the cited passage.",
  unknown_source: "It names a passage that was not read.",
};

type Hover = (body: ReactNode) => React.HTMLAttributes<HTMLButtonElement>;

/** The body must be the same object between renders, or the popover would lose its owner. */
function useStable(make: () => ReactNode): ReactNode {
  const kept = useRef<ReactNode>(undefined);
  return (kept.current ??= make());
}

function Chip({ s, answer, hover, onOpen }: { s: Numbered; answer: Answer; hover: Hover; onOpen: () => void }) {
  const body = useStable(() => {
    const text = answer.passages[s.source.passage_id] ?? "";
    return (
      <>
        <b>{s.source.citation}</b>
        <span className="soft">{titleOf(s.source.provision_id, answer.language)}</span>
        <Marked parts={s.quotes.length ? excerpt(text, s.quotes).parts : [{ text: text.slice(0, 260), hit: false }]} />
      </>
    );
  });
  return (
    <button type="button" className="chip" aria-label={`Source ${s.n}: ${s.source.citation}`} onClick={onOpen} {...hover(body)}>
      {s.n}
    </button>
  );
}

type InexactProps = { reason: string; lang: Lang; hover: Hover; onOpen: () => void };
function Inexact({ reason, lang, hover, onOpen }: InexactProps) {
  const body = useStable(() => (
    <>
      <b>Not exact</b>
      <span lang={lang}>{reason}</span>
    </>
  ));
  return (
    <button type="button" className="inexact" onClick={onOpen} {...hover(body)}>
      <AlertCircle aria-hidden="true" /> not exact
      {/* On touch there is no small window, so the reason is read out and shown in the panel. */}
      <span className="hidden" lang={lang}>
        : {reason}
      </span>
    </button>
  );
}

export const Marked = ({ parts }: { parts: { text: string; hit: boolean }[] }) => (
  <span className="law-text">
    {parts.map((part, n) => (part.hit ? <mark key={n}>{part.text}</mark> : <Fragment key={n}>{part.text}</Fragment>))}
  </span>
);

function Popover({ id, tip }: { id: string; tip: Tip }) {
  const width = Math.min(360, window.innerWidth - 24);
  const left = Math.max(12, Math.min(tip.at.left - 24, window.innerWidth - width - 12));
  const below = tip.at.top < window.innerHeight * 0.55;
  return (
    <div
      id={id}
      role="tooltip"
      className="popover"
      style={{
        width,
        left,
        ...(below ? { top: tip.at.bottom + 8 } : { bottom: window.innerHeight - tip.at.top + 8 }),
      }}
    >
      {tip.body}
    </div>
  );
}

const SHOWN = 4;

/** The cited passages as compact cards, before the text. */
export function SourceCards({ answer, onSource }: { answer: Answer; onSource: (n?: number) => void }) {
  const sources = sourcesOf(answer);
  if (!sources.length) return null;
  const more = sources.length > SHOWN;
  return (
    <ul className="cards" aria-label="Sources">
      {sources.slice(0, more ? SHOWN - 1 : SHOWN).map((s) => (
        <li key={s.n}>
          <button type="button" onClick={() => onSource(s.n)}>
            <span lang={answer.language}>{titleOf(s.source.provision_id, answer.language) || s.source.citation}</span>
            <small>
              <i>{s.n}</i> <span lang={answer.language}>{s.source.citation}</span>
            </small>
          </button>
        </li>
      ))}
      {more && (
        <li>
          <button type="button" onClick={() => onSource()}>
            <span>Show all {sources.length} sources</span>
            <small>
              {sources.slice(SHOWN - 1, SHOWN + 2).map((s) => (
                <i key={s.n}>{s.n}</i>
              ))}
              {sources.length > SHOWN + 2 && " …"}
            </small>
          </button>
        </li>
      )}
    </ul>
  );
}

/** Articles without numbers: found so far, or the closest ones when there is no answer. */
export function PlaceCards({ ids, lang, label }: { ids: string[]; lang: Lang; label: string }) {
  if (!ids.length) return null;
  return (
    <ul className="cards" aria-label={label} lang={lang}>
      {ids.slice(0, SHOWN).map((id) => (
        <li key={id}>
          <a href={`/${lang}/${id}/`} target="_blank" rel="noreferrer">
            <span>{titleOf(id, lang) || nameOf(id, lang)}</span>
            <small>{nameOf(id, lang)}</small>
          </a>
        </li>
      ))}
    </ul>
  );
}

type RelatedProps = { answer: Answer; onAsk: (question: string) => void; sub: "h2" | "h3" };
export function Related({ answer, onAsk, sub: Sub }: RelatedProps) {
  const questions = related(answer);
  if (!questions.length) return null;
  return (
    <section className="related" aria-label="Related questions">
      <Sub className="sub">Follow-ups</Sub>
      <ul lang={answer.language}>
        {questions.map((q) => (
          <li key={q}>
            <button type="button" onClick={() => onAsk(q)}>
              <CornerDownRight aria-hidden="true" /> {q}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
