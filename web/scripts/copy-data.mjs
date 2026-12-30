// Copies the law, the prompts, the recorded answers and the evaluation results into the site.
// They live elsewhere in the repository, so there is only one version of each.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const root = join(web, "..");
const target = join(web, "data");

mkdirSync(target, { recursive: true });
for (const [from, to] of [
  ["src/aiact/data/en.json", "en.json"],
  ["src/aiact/data/de.json", "de.json"],
  ["src/aiact/data/agent.json", "agent.json"],
  ["evals/results/answers.json", "answers.json"],
  ["evals/results/web_examples.json", "examples.json"],
  ["evals/results/retrieval.json", "retrieval.json"],
  ["evals/results/checker.json", "checker.json"],
]) {
  copyFileSync(join(root, from), join(target, to));
}

// Only names and titles, for the chapter tree in the browser.
const contents = Object.fromEntries(
  ["en", "de"].map((lang) => {
    const { provisions } = JSON.parse(readFileSync(join(target, `${lang}.json`), "utf-8"));
    const row = (p) => [
      p.id,
      p.title,
      p.chapter.split(":")[0]?.split(" ")[1] ?? "",
      p.section.split(": ")[1] ?? "",
      p.amended ? 1 : 0,
    ];
    return [lang, provisions.map(row)];
  }),
);
writeFileSync(join(target, "contents.json"), JSON.stringify(contents));
