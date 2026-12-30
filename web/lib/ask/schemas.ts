// What the model must return. The JSON schemas sent to it are exported from Python
// (schemas.json); a test checks that these types say the same.
import { z } from "zod";

const citation = z.object({ passage_id: z.string(), quote: z.string() });
const claim = z.object({ text: z.string(), citations: z.array(citation) });

export const schemas = {
  judge: z.object({
    sufficient: z.boolean(),
    missing: z.string(),
    open_provisions: z.array(z.string()),
    better_query: z.string(),
  }),
  write: z.object({
    found: z.boolean(),
    claims: z.array(claim),
    deciding_facts: z.array(z.object({ question: z.string(), passage_id: z.string() })),
    not_covered: z.string(),
  }),
  check: z.object({
    checks: z.array(
      z.object({
        claim: z.int(),
        verdict: z.enum(["supported", "partly", "unsupported"]),
        reason: z.string(),
      }),
    ),
  }),
  correct: z.object({ claims: z.array(claim) }),
};
export type Draft = z.infer<typeof schemas.write>;
export type DraftClaim = z.infer<typeof claim>;
