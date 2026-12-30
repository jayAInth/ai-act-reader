// Asks the running app the questions of the examples page and saves the answers as they come.
//   LLM_... npm run dev   then   node scripts/record-examples.mjs http://localhost:3000 [slug]
// MODEL_LABEL names the model in the saved file. The app must run with a real model. Each question takes about 4 to 7 model calls.
import { existsSync, readFileSync, writeFileSync } from "node:fs";

const QUESTIONS = {
  "screening-applicants": ["en", "We use AI software to rank job applicants. What do we have to do?"],
  "emotionserkennung": ["de", "Darf mein Arbeitgeber mit KI meine Stimmung in Videocalls auswerten?"],
  "price-of-certification": ["en", "How much does a conformity assessment by a notified body cost?"],
  "chatbot-disclosure": ["en", "Do we have to tell customers that they are talking to a chatbot?"],
};
const [origin = "http://localhost:3000", only] = process.argv.slice(2);
const file = new URL("../../evals/results/web_examples.json", import.meta.url);
const saved = existsSync(file) ? JSON.parse(readFileSync(file, "utf-8")) : { answers: [] };

async function step(path, body) {
  const response = await fetch(origin + path, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  const events = (await response.text()).trim().split("\n").map((line) => JSON.parse(line));
  const last = events.at(-1);
  if (last.type !== "result") throw new Error(`${path}: ${events.find((e) => e.type === "error")?.message}`);
  return last.data;
}

for (const [slug, [language, question]] of Object.entries(QUESTIONS)) {
  if (only && only !== slug) continue;
  const started = Date.now();
  let turn = await step("/api/ask", { question, language });
  let calls = 1;
  for (; turn.token; calls++) {
    // Like the website: a failed step is tried once more.
    const again = () => step("/api/ask/next", { token: turn.token });
    turn = await again().catch(again);
  }
  console.log(`${slug}: ${calls} model calls, ${Math.round((Date.now() - started) / 1000)} s, ${turn.answer.claims.length} statements`);
  const others = saved.answers.filter((x) => x.slug !== slug);
  const order = Object.keys(QUESTIONS);
  saved.answers = [...others, { slug, answer: turn.answer }].toSorted(
    (a, b) => order.indexOf(a.slug) - order.indexOf(b.slug),
  );
  saved.date = new Date().toISOString().slice(0, 10);
  saved.model = process.env.MODEL_LABEL ?? process.env.LLM_MODEL ?? saved.model;
  writeFileSync(file, `${JSON.stringify(saved, null, 1)}\n`);
}
