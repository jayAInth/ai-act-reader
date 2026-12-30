"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { Answer, Claim, Source } from "@/lib/answers";
import { markQuotes } from "@/lib/quotes";
import type { Lang } from "@/lib/search";

type Props = { answers: Answer[]; passages: Record<string, string> };

export function Answers({ answers, passages }: Props) {
  const [at, setAt] = useState(0);
  useEffect(() => {
    const wanted = Number(new URLSearchParams(window.location.search).get("n"));
    if (wanted >= 1 && wanted <= answers.length) setAt(wanted - 1);
  }, [answers.length]);
  const answer = answers[at];
  if (!answer) return null;
  const open = (n: number) => {
    setAt(n);
    window.history.replaceState(null, "", `?n=${n + 1}`);
    if (window.matchMedia("(max-width: 59.99rem)").matches) {
      document.getElementById("answer")?.scrollIntoView();
    }
  };
  return (
    <div className="answers">
      <ul className="picker" aria-label="Recorded questions">
        {answers.map((a, n) => (
          <li key={a.question}>
            <button type="button" aria-pressed={n === at} onClick={() => open(n)}>
              <span lang={a.language}>{a.question}</span>
              <small>{summary(a)}</small>
            </button>
          </li>
        ))}
      </ul>
      <section className="answer" id="answer" aria-live="polite">
        <h2 lang={answer.language}>{answer.question}</h2>
        {answer.status === "not_found" && (
          <p className="claim">
            Not found in the EU AI Act. The assistant searched, judged that the passages do not
            answer the question, and stopped.
          </p>
        )}
        {answer.claims.map((claim) => (
          <ClaimView key={claim.text} claim={claim} lang={answer.language} passages={passages} />
        ))}
        {answer.dropped.length > 0 && (
          <details>
            <summary>Left out of the answer ({answer.dropped.length})</summary>
            {answer.dropped.map((claim) => (
              <div className="claim" key={claim.text}>
                <p lang={answer.language}>{claim.text}</p>
                <p className="check no">
                  <b>{REASONS[claim.verdict] ?? "Not supported."}</b> {claim.reason}
                </p>
              </div>
            ))}
          </details>
        )}
        <details>
          <summary>What the assistant did ({answer.model_calls} model calls)</summary>
          <ol>
            {answer.steps.map((step, n) => (
              <li key={n}>{step}</li>
            ))}
          </ol>
        </details>
      </section>
    </div>
  );
}

const REASONS: Record<string, string> = {
  quote_not_found: "The quote is not in the cited passage.",
  unknown_source: "The cited passage was never retrieved.",
  unsupported: "The cited text does not say this.",
};

function summary(a: Answer): string {
  if (a.status === "not_found") return "Not found in the Act";
  const caution = a.claims.filter((c) => c.verdict === "partly").length;
  const claims = `${a.claims.length} ${a.claims.length === 1 ? "claim" : "claims"}`;
  return caution ? `${claims}, ${caution} with a caution` : claims;
}

type ClaimProps = { claim: Claim; lang: Lang; passages: Record<string, string> };

function ClaimView({ claim, lang, passages }: ClaimProps) {
  const groups = new Map<string, Source[]>();
  for (const s of claim.sources) {
    groups.set(s.passage_id, [...(groups.get(s.passage_id) ?? []), s]);
  }
  return (
    <div className="claim">
      <p lang={lang}>{claim.text}</p>
      {[...groups].map(([id, sources]) => (
        <blockquote className="source" key={id} style={{ margin: 0 }} lang={lang}>
          <header>
            <Link href={`/${lang}/${sources[0]?.provision_id}/#${id}`}>{sources[0]?.citation}</Link>
          </header>
          {/* A long passage scrolls, so it must be reachable by keyboard. */}
          <p tabIndex={0}>
            {markQuotes(
              passages[`${lang}:${id}`] ?? "",
              sources.map((s) => s.quote),
            ).map((part, n) => (part.hit ? <mark key={n}>{part.text}</mark> : part.text))}
          </p>
        </blockquote>
      ))}
      <p className={claim.verdict === "supported" ? "check" : "check no"}>
        <b>{claim.verdict === "supported" ? "Checked: supported." : "Not exact."}</b> {claim.reason}
      </p>
    </div>
  );
}
