"use client";
import {
  type ReactNode,
  createContext,
  use,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { type Failure, type StepView, useLive } from "@/lib/live/use-live";
import type { Lang } from "@/lib/search";
import { asPrevious } from "./text";
import { threadStore } from "./threads";
import type { Answer, Turn } from "./types";

const upsert = (steps: StepView[], step: StepView) =>
  steps.some((s) => s.id === step.id)
    ? steps.map((s) => (s.id === step.id ? step : s))
    : [...steps, step];

/**
 * One question from start to answer: the first request, then one request per further step.
 * It lives above the pages, so a visitor can read an article while the answer is written.
 */
function useAskState() {
  const first = useLive<Turn>("/api/ask");
  const more = useLive<Turn>("/api/ask/next");
  const [running, setRunning] = useState<string>();
  const [steps, setSteps] = useState<StepView[]>([]);
  const [reading, setReading] = useState<string[]>([]);
  const [failed, setFailed] = useState<{ thread: string; at: "first" | "more" }>();
  const busy = useRef(false);
  const stopped = useRef(false);

  useEffect(() => {
    if (busy.current) setSteps((old) => [...first.steps, ...more.steps].reduce(upsert, old));
  }, [first.steps, more.steps]);

  const follow = useCallback(
    async (id: string, start: () => Promise<Turn | undefined>, begin: StepView, at: "first" | "more") => {
      busy.current = true;
      stopped.current = false;
      setRunning(id);
      setReading([]);
      setSteps([begin]);
      setFailed({ thread: id, at });
      let turn = await start();
      while (turn && "token" in turn) {
        const { token, next } = turn;
        setReading(turn.reading);
        threadStore.change(id, (t) => (t.open ? { ...t, open: { ...t.open, pending: { token, next } } } : t));
        setSteps((old) => upsert(old.map((s) => ({ ...s, state: "done" })), { ...next, state: "active" }));
        setFailed({ thread: id, at: "more" });
        turn = await more.run({ token });
        // One slow or failed step is common enough to try again before asking the visitor.
        if (!turn && !stopped.current) turn = await more.run({ token });
      }
      busy.current = false;
      setRunning(undefined);
      if (turn) {
        setFailed(undefined);
        threadStore.answer(id, turn.answer);
      }
    },
    [more.run],
  );

  const launch = useCallback(
    (id: string) => {
      const thread = threadStore.find(id);
      if (busy.current || !thread?.open) return;
      const { question, language, pending } = thread.open;
      const last = thread.turns.at(-1);
      if (pending) {
        void follow(id, () => more.run({ token: pending.token }), { ...pending.next, state: "active" }, "more");
      } else {
        const input = { question, language, previous: last && asPrevious(last) };
        void follow(id, () => first.run(input), { id: "search", label: "Searching the Act", state: "active" }, "first");
      }
    },
    [first.run, more.run, follow],
  );

  /** Ask in a new thread, or as a follow-up in an existing one. Returns the id of the thread. */
  const ask = useCallback(
    (question: string, language: Lang, thread?: string, after?: Answer): string | undefined => {
      if (busy.current) return undefined;
      const open = { question, language };
      const id = thread ?? crypto.randomUUID();
      if (thread) threadStore.change(thread, (t) => ({ ...t, at: Date.now(), open }));
      else threadStore.add({ id, at: Date.now(), turns: after ? [after] : [], open });
      launch(id);
      return id;
    },
    [launch],
  );

  const stop = useCallback(() => {
    stopped.current = true;
    first.stop();
    more.stop();
  }, [first.stop, more.stop]);

  // An expired or refused step cannot be continued, only asked again.
  const code = more.error?.code;
  const broken = failed?.at === "more" && (code === "bad_input" || code === "forbidden") ? failed.thread : undefined;
  useEffect(() => {
    if (!broken) return;
    threadStore.change(broken, (t) => (t.open ? { ...t, open: { ...t.open, pending: undefined } } : t));
  }, [broken]);

  const error: Failure | undefined = running || !failed ? undefined : { first, more }[failed.at].error;
  // A refused question says that the limit is reached before the counter does.
  const refused = ["limit_visitor", "limit_global"].includes(first.error?.code ?? "");
  const left = refused ? 0 : first.quota?.remaining;
  return useMemo(
    () => ({
      running,
      steps,
      reading,
      /** What went wrong in this thread, if anything did since the page was opened. */
      errorOf: (thread: string) => (failed?.thread === thread ? error : undefined),
      ready: first.live !== undefined,
      closed: first.live?.ready === false || left === 0,
      left,
      limit: first.quota?.limit,
      notice:
        first.live?.ready === false
          ? first.live.message
          : left === 0
            ? first.error?.code === "limit_global"
              ? "All free questions for today are used up. Search, the Act and the examples still work."
              : "You have used today's free questions. Search, the Act and the examples still work."
            : undefined,
      ask,
      again: launch,
      stop,
    }),
    [running, steps, reading, failed, error, first.live, first.quota, first.error, left, ask, launch, stop],
  );
}

const Context = createContext<ReturnType<typeof useAskState> | undefined>(undefined);
export function AskProvider({ children }: { children: ReactNode }) {
  return <Context value={useAskState()}>{children}</Context>;
}
export function useAsk() {
  const value = use(Context);
  if (!value) throw new Error("AskProvider is missing");
  return value;
}
