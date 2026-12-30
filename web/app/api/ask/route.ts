import { randomUUID } from "node:crypto";
import { askInput } from "@/lib/ask/input";
import { advance, begin } from "@/lib/ask/run";
import { turn } from "@/lib/ask/token";
import { liveRoute } from "@/lib/live/route";

export const maxDuration = 60;

/** A new question. This is the only request that counts against the daily limit. */
export const POST = liveRoute({
  input: askInput,
  maxBytes: 24_000,
  run: async (input, { step, signal }) => {
    const state = begin(input, randomUUID());
    step("search", state.steps[0] ?? "", "done");
    return turn(state, await advance(state, { step, signal }));
  },
});
