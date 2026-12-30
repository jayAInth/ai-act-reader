"use client";
import { useSyncExternalStore } from "react";
import type { Lang } from "@/lib/search";
import type { Answer } from "./types";

/** A question that has no answer yet: running, stopped or failed. */
export type Open = {
  question: string;
  language: Lang;
  /** The signed state of the run, if it got past the first step. */
  pending?: { token: string; next: { id: string; label: string } };
};
export type Thread = { id: string; at: number; turns: Answer[]; open?: Open };

// Kept in this browser only. The visitor can delete single questions or all of them.
const KEY = "aiact:threads";
const MAX_THREADS = 30;
const MAX_TURNS = 10;
const NONE: Thread[] = [];

let threads: Thread[] | undefined;
const listeners = new Set<() => void>();

function read(): Thread[] {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "[]") as Thread[];
    return Array.isArray(saved) ? saved.filter((t) => t.id && Array.isArray(t.turns)) : NONE;
  } catch {
    return NONE;
  }
}
const get = () => (threads ??= read());

function set(next: Thread[]): void {
  threads = next.slice(0, MAX_THREADS);
  // If the storage is full, the oldest questions go first. If it is blocked, memory is enough.
  for (let keep = threads.length; keep >= 0; keep -= 5) {
    try {
      localStorage.setItem(KEY, JSON.stringify(threads.slice(0, keep)));
      break;
    } catch {
      continue;
    }
  }
  for (const tell of listeners) tell();
}
const subscribe = (tell: () => void) => {
  const other = (e: StorageEvent) => {
    if (e.key !== KEY && e.key !== null) return;
    threads = undefined;
    tell();
  };
  listeners.add(tell);
  window.addEventListener("storage", other);
  return () => {
    listeners.delete(tell);
    window.removeEventListener("storage", other);
  };
};

export const useThreads = () => useSyncExternalStore(subscribe, get, () => NONE);
export const titleOfThread = (t: Thread) => t.turns[0]?.question ?? t.open?.question ?? "";

export const threadStore = {
  find: (id: string) => get().find((t) => t.id === id),
  add: (thread: Thread) => set([thread, ...get()]),
  change: (id: string, change: (t: Thread) => Thread) =>
    set(get().map((t) => (t.id === id ? change(t) : t))),
  answer: (id: string, answer: Answer) =>
    threadStore.change(id, (t) => ({
      id: t.id,
      at: Date.now(),
      turns: [...t.turns, answer].slice(-MAX_TURNS),
    })),
  remove: (id: string) => set(get().filter((t) => t.id !== id)),
  clear: () => set([]),
};
