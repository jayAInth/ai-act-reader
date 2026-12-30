"use client";

import { ArrowRight, FileText, MessageSquareText } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import { useThreads } from "@/lib/ask/threads";
import { useAsk } from "@/lib/ask/use-ask";
import { nameOf } from "@/lib/contents";
import type { Lang } from "@/lib/search";
import { Composer } from "./composer";
import { engine, useMatches } from "./search";
import { ThreadView } from "./thread";

type Example = { slug: string; question: string; language: Lang };
type Props = { version: string; examples: Example[] };

/** "/" is the empty composer, "/?t=<id>" one of the visitor's own threads. */
export function Home({ version, examples }: Props) {
  const [params, setParams] = useState<{ thread?: string; text?: string }>({});
  const threads = useThreads();
  const thread = threads.find((t) => t.id === params.thread);
  return (
    <>
      <Suspense>
        <Address onChange={setParams} />
      </Suspense>
      {thread ? (
        <ThreadView key={thread.id} thread={thread} version={version} />
      ) : (
        <Start key={params.text} examples={examples} text={params.text} />
      )}
    </>
  );
}

function Address({ onChange }: { onChange: (p: { thread?: string; text?: string }) => void }) {
  const params = useSearchParams();
  const thread = params.get("t") ?? undefined;
  const text = params.get("q") ?? undefined;
  useEffect(() => {
    onChange({ thread, text });
    // The inline script in the layout hides the empty page while a thread is loading.
    delete document.documentElement.dataset.thread;
  }, [thread, text, onChange]);
  return null;
}

function Start({ examples, text: given }: { examples: Example[]; text?: string }) {
  const [text, setText] = useState(given ?? "");
  const [lang, setLang] = useState<Lang>("en");
  const { ask } = useAsk();
  const router = useRouter();
  const field = useRef<HTMLTextAreaElement>(null);
  const { found, failed } = useMatches(text, lang, 5);
  useEffect(() => {
    if (window.matchMedia("(hover: hover)").matches) field.current?.focus();
    engine("en").catch(() => {});
  }, []);
  return (
    <main id="main" className="start" tabIndex={-1}>
      <h1>What do you want to know about the EU AI Act?</h1>
      <Composer
        ref={field}
        size="large"
        label="Your question"
        placeholder="Ask in English or German"
        text={text}
        onText={setText}
        onLanguage={setLang}
        onAsk={(question, language) => {
          const id = ask(question, language);
          if (id) router.push(`/?t=${id}`);
          return Boolean(id);
        }}
      />
      {failed && <p className="problem">The text of the Act could not be loaded. Check your connection.</p>}
      {found ? (
        <section className="rows" aria-label="Matching articles">
          <h2>{found.hits.length ? "Go straight to an article" : "No article contains these words. You can still ask."}</h2>
          <ul lang={found.lang}>
            {found.hits.map((hit) => (
              <li key={hit.provisionId}>
                <Link href={`/${found.lang}/${hit.provisionId}/#${hit.passage.id}`} prefetch={false}>
                  <FileText />
                  <span>
                    <b>{nameOf(hit.provisionId, found.lang)}</b> {hit.title}
                  </span>
                  <ArrowRight />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : (
        <section className="chips" aria-label="Finished answers">
          <h2>Or open a finished answer</h2>
          <ul>
            {examples.map((x) => (
              <li key={x.slug}>
                <Link href={`/examples/${x.slug}/`} lang={x.language}>
                  <MessageSquareText aria-hidden="true" /> {x.question}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}
