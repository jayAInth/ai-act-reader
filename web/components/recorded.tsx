"use client";

import { useState } from "react";
import type { Answer } from "@/lib/ask/types";
import { AnswerText, SourceCards } from "./answer";
import { SourcePanel } from "./source-panel";

type Props = { answers: Answer[]; version: string; origin: string };

/** The answers of the evaluation run, one under the other, each closed at first. */
export function Recorded({ answers, version, origin }: Props) {
  const [shown, setShown] = useState<{ at: number; n?: number }>();
  const answer = shown && answers[shown.at];
  return (
    <>
      <div className="runs">
        {answers.map((a, at) => {
          const open = (n?: number) => setShown({ at, n });
          return (
            <details key={a.question}>
              <summary lang={a.language}>{a.question}</summary>
              <SourceCards answer={a} onSource={open} />
              <AnswerText answer={a} version={version} origin={origin} onSource={open} />
            </details>
          );
        })}
      </div>
      {answer && (
        <SourcePanel
          answer={answer}
          open={shown.n}
          onOpen={(n) => setShown({ at: shown.at, n })}
          onClose={() => setShown(undefined)}
        />
      )}
    </>
  );
}
