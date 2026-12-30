import { z } from "zod";
import { countFollowUp } from "@/lib/ask/cap";
import { advance } from "@/lib/ask/run";
import { read, turn } from "@/lib/ask/token";
import { liveRoute } from "@/lib/live/route";

export const maxDuration = 60;

/** The next step of a question that was already counted. The signed token proves it. */
export const POST = liveRoute({
  input: z.object({ token: z.string().min(1).max(120_000) }),
  maxBytes: 128_000,
  charge: false,
  run: async ({ token }, { step, signal }) => {
    const state = read(token);
    await countFollowUp(state.id);
    return turn(state, await advance(state, { step, signal }));
  },
});
