import "server-only";
import { open, seal } from "@/lib/live/sign";
import { type State, placesRead, upcoming } from "./run";
import type { Answer, Turn } from "./types";

const PURPOSE = "ask-step-1";

export const read = (token: string) => open<State>(PURPOSE, token);

export const turn = (state: State, answer: Answer | undefined): Turn =>
  answer ? { answer } : { token: seal(PURPOSE, state), next: upcoming(state), reading: placesRead(state) };
