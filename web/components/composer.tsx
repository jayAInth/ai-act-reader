"use client";

import { ArrowUp, Square } from "lucide-react";
import Link from "next/link";
import { type ReactNode, type Ref, useState } from "react";
import { useAsk } from "@/lib/ask/use-ask";
import { type Lang, guessLanguage } from "@/lib/search";

const MAX = 1_000;

type Props = {
  placeholder: string;
  label: string;
  /** Returns false if the question could not be asked, so that the text stays. */
  onAsk: (question: string, language: Lang) => boolean;
  /** The language used until the text says something else. */
  base?: Lang;
  text: string;
  onText: (text: string) => void;
  onLanguage?: (language: Lang) => void;
  size?: "large" | "dock" | "small";
  autoFocus?: boolean;
  shortcut?: boolean;
  /** Shown above the field, inside the same frame. */
  above?: ReactNode;
  ref?: Ref<HTMLTextAreaElement>;
};

/** The one place to type a question. Enter asks, Shift and Enter starts a new line. */
export function Composer(props: Props) {
  const { placeholder, label, onAsk, base = "en", text, onText, onLanguage, size = "dock", shortcut = true } = props;
  const { running, stop, closed, notice, left, limit, ready } = useAsk();
  const [picked, setPicked] = useState<Lang>();
  const [problem, setProblem] = useState("");
  const lang = picked ?? guessLanguage(text, base);
  const long = text.trim().length > MAX;

  const send = () => {
    if (running || closed) return;
    const clean = text.trim();
    const wrong = !clean
      ? "Type a question first."
      : long
        ? `Shorten the question to 1,000 characters. It has ${clean.length.toLocaleString("en")} now.`
        : /\p{L}{2}/u.test(clean)
          ? ""
          : "Write the question in words.";
    setProblem(wrong);
    if (!wrong && onAsk(clean, lang)) {
      onText("");
      setPicked(undefined);
    }
  };
  const id = `q-${size}`;
  // The reader is in the language of the law text, the rest of the app in English.
  const german = size === "small" && base === "de";
  return (
    <div className={size === "dock" ? "composer" : `composer ${size}`}>
      <form
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          send();
        }}
      >
        {/* The copy of the text behind the field gives it its height. */}
        <div className="grow" data-text={`${text} `}>
          <textarea
            ref={props.ref}
            id={id}
            rows={1}
            aria-label={label}
            autoComplete="off"
            enterKeyHint="send"
            // The page is about this field, so it is ready to type into.
            autoFocus={props.autoFocus}
            data-shortcut={shortcut ? "" : undefined}
            placeholder={placeholder}
            value={text}
            aria-invalid={problem ? true : undefined}
            aria-describedby={problem ? `${id}-problem` : undefined}
            onChange={(event) => {
              const next = event.target.value;
              setProblem("");
              onText(next);
              onLanguage?.(picked ?? guessLanguage(next, base));
            }}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                send();
              }
            }}
          />
        </div>
        <div className="tools">
          <div className="segments text" role="group" aria-label="Language of the answer">
            {(["en", "de"] as const).map((l) => (
              <button
                key={l}
                type="button"
                lang={l}
                aria-pressed={lang === l}
                onClick={() => {
                  setPicked(l);
                  onLanguage?.(l);
                }}
              >
                {l === "en" ? "English" : "Deutsch"}
              </button>
            ))}
          </div>
          <span className="left">
            {ready &&
              !notice &&
              (german ? (
                <>
                  Heute noch {left} <span>von {limit} Fragen</span>
                </>
              ) : (
                <>
                  {left} <span>of {limit} questions </span>left today
                </>
              ))}
          </span>
          {running ? (
            <button
              type="button"
              className="send"
              aria-label="Stop"
              title="Stop"
              // Stop takes the place of Ask, so the second click of a double click lands here.
              onClick={(event) => event.detail < 2 && stop()}
            >
              <Square fill="currentColor" />
            </button>
          ) : (
            <button type="submit" className="send" aria-label="Ask" title="Ask" disabled={closed || !text.trim()}>
              <ArrowUp />
            </button>
          )}
        </div>
      </form>
      {problem && (
        <p id={`${id}-problem`} className="problem" role="alert" lang="en">
          {problem}
        </p>
      )}
      {notice && <p className="notice" lang="en">{notice}</p>}
      <p className="fine">
        {german
          ? "Ihr Text geht an einen KI-Dienst, der die Antwort erstellt. Wir speichern ihn nicht. Geben Sie keine persönlichen oder vertraulichen Daten ein."
          : "Your text goes to an AI service to create the answer. We do not store it. Do not enter personal or confidential data."}{" "}
        <Link href="/privacy/">{german ? "Datenschutz (Englisch)" : "Privacy"}</Link>
      </p>
    </div>
  );
}
