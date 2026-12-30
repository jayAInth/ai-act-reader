// Copies the law, the recorded answers and the evaluation results into the site.
// They live elsewhere in the repository, so there is only one version of each.
import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const root = join(web, "..");
const target = join(web, "data");

mkdirSync(target, { recursive: true });
for (const [from, to] of [
  ["src/aiact/data/en.json", "en.json"],
  ["src/aiact/data/de.json", "de.json"],
  ["evals/results/answers.json", "answers.json"],
  ["evals/results/retrieval.json", "retrieval.json"],
  ["evals/results/checker.json", "checker.json"],
]) {
  copyFileSync(join(root, from), join(target, to));
}
