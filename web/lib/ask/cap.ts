import "server-only";
import { LiveError } from "@/lib/live/errors";
import { DynamoStore, MemoryStore, type Store } from "@/lib/live/quota";

// A signed token could be sent again and again. So each follow-up step is also counted per
// run, in the same table as the daily limits. The longest run needs 6 follow-up steps; the
// rest is for "Continue" after an interruption.
export const MAX_FOLLOW_UPS = 10;

const shared = ((globalThis as Record<string, unknown>).__runs ??= {}) as { store?: Store };

export async function countFollowUp(run: string): Promise<void> {
  const table = process.env.QUOTA_TABLE?.trim();
  const store = (shared.store ??= table ? new DynamoStore(table) : new MemoryStore());
  const key = `${process.env.APP_NAME?.trim() || "app"}#run#${run}`;
  let full: number;
  try {
    full = await store.take([{ key, limit: MAX_FOLLOW_UPS }], Math.floor(Date.now() / 1000) + 86_400);
  } catch (e) {
    console.error("run counter failed", e instanceof Error ? e.name : "unknown");
    throw new LiveError("limit_unavailable");
  }
  if (full >= 0) throw new LiveError("forbidden", "This answer was interrupted too often. Ask the question again.");
}
