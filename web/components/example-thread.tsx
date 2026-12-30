"use client";

import { useRouter } from "next/navigation";
import type { Answer } from "@/lib/ask/types";
import { useAsk } from "@/lib/ask/use-ask";
import { ThreadFrame } from "./thread";

type Props = { answer: Answer; version: string; origin: string };

/** A saved answer. A follow-up starts the visitor's own thread from it. */
export function ExampleThread({ answer, version, origin }: Props) {
  const { ask } = useAsk();
  const router = useRouter();
  return (
    <ThreadFrame
      turns={[answer]}
      version={version}
      origin={origin}
      onAsk={(question, language) => {
        const id = ask(question, language, undefined, answer);
        if (id) router.push(`/?t=${id}`);
        return Boolean(id);
      }}
    />
  );
}
