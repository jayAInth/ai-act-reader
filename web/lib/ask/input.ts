import { z } from "zod";
import setup from "@/data/agent.json";

const { question_chars, previous_chars } = setup.limits;

export const askInput = z.object({
  question: z
    .string()
    .trim()
    .min(1, "Type a question first.")
    .max(question_chars, `Shorten the question to ${question_chars.toLocaleString("en")} characters.`)
    .regex(/\p{L}{2}/u, "Write the question in words."),
  language: z.enum(["en", "de"]),
  previous: z
    .object({
      question: z.string().max(question_chars),
      answer: z.string().max(previous_chars),
      passageIds: z.array(z.string().max(40)).max(12),
    })
    .optional(),
});
