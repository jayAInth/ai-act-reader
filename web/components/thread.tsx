"use client";

import {
  BookOpenText,
  Check,
  ChevronRight,
  Copy,
  Download,
  PanelRight,
  Pencil,
  RotateCcw,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { type ReactNode, useCallback, useEffect, useRef, useState } from "react";
import { asText, sourcesOf } from "@/lib/ask/text";
import { type Open, type Thread, threadStore } from "@/lib/ask/threads";
import type { Answer } from "@/lib/ask/types";
import { useAsk } from "@/lib/ask/use-ask";
import type { StepView } from "@/lib/live/use-live";
import { AnswerText, PlaceCards, Related, SourceCards } from "./answer";
import { Composer } from "./composer";
import { useMatches } from "./search";
import { SourcePanel } from "./source-panel";

type Shown = { turn: number; n?: number };
type FrameProps = {
  turns: Answer[];
  version: string;
  origin?: string;
  /** Shown in the bar while there is no answer yet. */
  heading?: string;
  /** Returns false if the question could not be asked. */
  onAsk: (question: string, language: Answer["language"]) => boolean;
  /** Extra buttons for the last answer. */
  actions?: ReactNode;
  /** Text to put into the composer, for a question that is edited. */
  draft?: string;
  children?: ReactNode;
};

/** Questions and answers with the sources beside them and the composer below. */
export function ThreadFrame({ turns, version, origin, heading, onAsk, actions, draft, children }: FrameProps) {
  const [shown, setShown] = useState<Shown>();
  const [text, setText] = useState("");
  const field = useRef<HTMLTextAreaElement>(null);
  const opener = useRef<HTMLElement>(null);
  useEffect(() => {
    if (!draft) return;
    setText(draft);
    field.current?.focus();
  }, [draft]);
  const close = useCallback(() => {
    setShown(undefined);
    opener.current?.focus();
  }, []);
  const [passed, setPassed] = useState(false);
  useEffect(() => {
    const heading = document.querySelector(".turns h1");
    if (!heading) return;
    const watch = new IntersectionObserver(([x]) => setPassed(!x?.isIntersecting), {
      rootMargin: "-56px 0px 0px",
    });
    watch.observe(heading);
    return () => watch.disconnect();
  }, [turns.length, heading]);
  const answer = shown && turns[shown.turn];
  const last = turns.at(-1);
  const show = (turn: number, n?: number) => {
    if (!shown) opener.current = document.activeElement as HTMLElement;
    setShown({ turn, n });
  };
  return (
    <div className={answer ? "with-panel" : undefined}>
      <main id="main" className="thread" tabIndex={-1}>
        <header className={passed ? "bar on" : "bar"}>
          <span lang={last?.language} aria-hidden="true">{turns[0]?.question ?? heading}</span>
          {last && last.claims.length > 0 && (
            <button
              type="button"
              className="button"
              aria-expanded={Boolean(answer)}
              onClick={() => (answer ? close() : show(turns.length - 1))}
            >
              <PanelRight aria-hidden="true" /> Sources ({sourcesOf(last).length})
            </button>
          )}
        </header>
        <div className="turns">
          {turns.map((turn, i) => {
            const open = (n?: number) => show(i, n);
            const cited = turn.status === "answered" ? sourcesOf(turn).length : 0;
            return (
              <article className="turn" key={i} id={`turn-${i + 1}`}>
                <Question first={i === 0} answer={turn} />
                {turn.status === "answered" ? (
                  <SourceCards answer={turn} onSource={open} />
                ) : (
                  <Closest answer={turn} />
                )}
                <AnswerText
                  answer={turn}
                  version={version}
                  origin={origin}
                  onSource={open}
                  sub={i ? "h3" : "h2"}
                />
                <Actions answer={turn} version={version}>
                  {i === turns.length - 1 && !children && actions}
                  {cited > 0 && (
                    <button type="button" className="pill" onClick={() => open()}>
                      <BookOpenText aria-hidden="true" /> {cited} {cited === 1 ? "source" : "sources"}
                    </button>
                  )}
                </Actions>
                {i === turns.length - 1 && !children && turn.status === "answered" && (
                  <Related
                    answer={turn}
                    sub={i ? "h3" : "h2"}
                    onAsk={(question) => {
                      setText(question);
                      field.current?.focus();
                    }}
                  />
                )}
              </article>
            );
          })}
          {children}
        </div>
        <div className="dock">
          <Composer
            ref={field}
            label="Ask a follow-up"
            placeholder="Ask a follow-up"
            base={turns.at(-1)?.language}
            text={text}
            onText={setText}
            onAsk={onAsk}
          />
        </div>
      </main>
      {answer && (
        <SourcePanel answer={answer} open={shown.n} onOpen={(n) => setShown({ turn: shown.turn, n })} onClose={close} />
      )}
    </div>
  );
}

function Question({ first, answer }: { first: boolean; answer: { question: string; language: string } }) {
  const Heading = first ? "h1" : "h2";
  return (
    <Heading className={answer.question.length > 140 ? "question long" : "question"} lang={answer.language}>
      {answer.question}
    </Heading>
  );
}

function Closest({ answer }: { answer: Answer }) {
  const { found } = useMatches(answer.question, answer.language, 4);
  return <PlaceCards ids={found?.hits.map((h) => h.provisionId) ?? []} lang={answer.language} label="Closest articles" />;
}

/** One of the visitor's own threads. */
export function ThreadView({ thread, version }: { thread: Thread; version: string }) {
  const { running, steps, reading, errorOf, ask, again } = useAsk();
  const router = useRouter();
  const [said, setSaid] = useState("");
  const [draft, setDraft] = useState<string>();
  const live = running === thread.id;
  const { open } = thread;
  const count = thread.turns.length;

  // A new question moves to the top of the page, the finished answer is announced.
  const before = useRef(count);
  useEffect(() => {
    if (open) document.getElementById("open")?.scrollIntoView({ block: "start" });
  }, [open?.question]);
  useEffect(() => {
    if (count > before.current) {
      setSaid("The answer is ready.");
      const turn = document.getElementById(`turn-${count}`);
      const heading = turn?.querySelector<HTMLElement>("h1, h2");
      if (heading && (!document.activeElement || document.activeElement === document.body)) {
        heading.tabIndex = -1;
        heading.focus({ preventScroll: true });
      }
    }
    before.current = count;
  }, [count]);

  const edit = () => {
    if (!open) return;
    if (count) {
      setDraft(open.question);
      threadStore.change(thread.id, ({ id, at, turns }) => ({ id, at, turns }));
    } else {
      router.replace(`/?q=${encodeURIComponent(open.question)}`);
      threadStore.remove(thread.id);
    }
  };
  const last = thread.turns.at(-1);
  return (
    <>
      <p className="hidden" role="status">
        {said}
      </p>
      <ThreadFrame
        turns={thread.turns}
        version={version}
        heading={open?.question}
        draft={draft}
        onAsk={(question, language) => {
          setDraft(undefined);
          return Boolean(ask(question, language, thread.id));
        }}
        actions={
          <button
            type="button"
            className="icon"
            aria-label="Ask again as a new question"
            title="Ask again as a new question"
            onClick={() => last && router.push(`/?q=${encodeURIComponent(last.question)}`)}
          >
            <RotateCcw />
          </button>
        }
      >
        {open && (
          <article className="turn" id="open">
            <Question first={!count} answer={open} />
            {live ? (
              <Waiting open={open} steps={steps} reading={reading} />
            ) : (
              <Trouble open={open} error={errorOf(thread.id)} onAgain={() => again(thread.id)} onEdit={edit} />
            )}
          </article>
        )}
      </ThreadFrame>
    </>
  );
}

const FIRST_HITS = 7;
function Waiting({ open, steps, reading }: { open: Open; steps: StepView[]; reading: string[] }) {
  // The browser runs the same search, so the first articles are known before the server answers.
  const { found } = useMatches(open.question, open.language, 4);
  const start = found?.hits.map((h) => h.provisionId) ?? [];
  // Articles that were opened on purpose say more than the first word matches.
  const opened = reading.slice(FIRST_HITS).filter((id) => !start.includes(id) && id !== "art-113");
  const ids = [...opened, ...start];
  const now = steps.findLast((s) => s.state === "active") ?? steps.at(-1);
  return (
    <>
      <PlaceCards ids={ids} lang={open.language} label="Articles found so far" />
      <details className="live">
        <summary>
          <span className="spinner" aria-hidden="true" />
          <span role="status">{now?.label}</span>
          <ChevronRight aria-hidden="true" />
        </summary>
        <ol>
          {steps.map((s) => (
            <li key={s.id} className={s.state}>
              {s.state === "done" ? <Check aria-hidden="true" /> : <span className="dot" aria-hidden="true" />}
              {s.label}
            </li>
          ))}
        </ol>
      </details>
      <div className="skeleton" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>
    </>
  );
}

type TroubleProps = {
  open: Open;
  error?: { code: string; message: string };
  onAgain: () => void;
  onEdit: () => void;
};
function Trouble({ open, error, onAgain, onEdit }: TroubleProps) {
  const { closed } = useAsk();
  const message = !error
    ? "This answer was interrupted."
    : error.code === "timeout"
      ? "The AI service took too long."
      : error.code.startsWith("limit_")
        ? "This question was not asked, because the free questions for today are used up. It stays here until tomorrow."
        : error.message.replace(/ ?Your text is still here\./, "");
  return (
    <div className="trouble">
      <p role="alert">{message}</p>
      <div>
        {(open.pending || !closed) && (
          <button type="button" className="button strong" onClick={onAgain}>
            {open.pending ? "Continue" : "Try again"}
          </button>
        )}
        <button type="button" className="button" onClick={onEdit}>
          <Pencil aria-hidden="true" /> Edit question
        </button>
        {open.pending && <small>Continuing does not count as a new question.</small>}
      </div>
    </div>
  );
}

function Actions({ answer, version, children }: { answer: Answer; version: string; children?: ReactNode }) {
  const [said, setSaid] = useState("");
  const text = () => asText(answer, window.location.origin, version);
  const tell = (message: string) => {
    setSaid(message);
    setTimeout(() => setSaid(""), 3_000);
  };
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text());
      tell("Copied with citations");
    } catch {
      tell("Copying was blocked. Use download instead.");
    }
  };
  const download = () => {
    const url = URL.createObjectURL(new Blob([text()], { type: "text/plain;charset=utf-8" }));
    Object.assign(document.createElement("a"), { href: url, download: "ai-act-answer.txt" }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1_000);
    tell("Downloaded as text");
  };
  return (
    <div className="actions">
      <button type="button" className="icon" aria-label="Copy answer" title="Copy answer" onClick={copy}>
        {said.startsWith("Copied") ? <Check /> : <Copy />}
      </button>
      <button type="button" className="icon" aria-label="Download answer" title="Download answer" onClick={download}>
        <Download />
      </button>
      {children}
      <span role="status">{said}</span>
    </div>
  );
}
