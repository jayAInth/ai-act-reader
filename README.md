# AI Act Reader

Ask about the EU AI Act in English or German and get an answer in which every claim quotes the article, recital or annex it comes from and is checked against it, or a plain "not found".

**Use it: [ai-act-reader-8ij0ig.amplify.app](https://ai-act-reader-8ij0ig.amplify.app)** - no account, a few free questions per day.

![An answer with numbered sources and the panel with the full passage, the quoted words marked](docs/screens/desktop-panel.png)

**Not legal advice.** This is an unofficial tool. Only the Official Journal of the European Union is authentic.

## Which version of the law

The Act was changed in July 2026 by [Regulation (EU) 2026/1744](https://eur-lex.europa.eu/eli/reg/2026/1744/oj). Among other things it moved the start of the high-risk rules to 2 December 2027 (Annex III) and 2 August 2028 (Annex I), and added two prohibited practices and six articles. An assistant built on the 2024 text gets these wrong.

| Part | Text used |
|---|---|
| 119 articles, 14 annexes | EUR-Lex consolidated version of 27 July 2026, CELEX `02024R1689-20260727` |
| 180 recitals | Official Journal of 12 July 2024. Consolidated versions leave recitals out, so these may describe rules that have since changed |

Checked on EUR-Lex on 30 December 2026: no later consolidated version. Consolidated texts are a documentation aid and have no legal effect.

## Quick start

You need [uv](https://docs.astral.sh/uv/). It fetches Python 3.12 itself if needed.

```bash
uv sync
uv run aiact search "What is a high-risk AI system?"
uv run aiact show "Article 6" --lang de
uv run aiact demo        # recorded real answers, labelled as recorded
uv run aiact index       # once: 118 MB model, turns on hybrid search
```

No key, account or database is needed for any of this. For live answers, point it at an OpenAI-compatible endpoint that supports JSON-schema output:

```bash
export LLM_BASE_URL=https://api.openai.com/v1 LLM_API_KEY=... LLM_MODEL=...
uv run aiact ask "How high are the fines for prohibited practices?" --steps
```

### Website

```bash
cd web && npm ci
cp .env.example .env.local     # fill in LLM_BASE_URL, LLM_API_KEY, LLM_MODEL
npm run dev                    # Node 24, http://localhost:3000
```

Without a key the site still works: search while typing, the whole Act in both languages, and saved answers. For a production build on your own machine run `npm run build` and `QUOTA_MEMORY_OK=1 npm start`.

It is a Next.js app: a question field with a thread of answers, and a reader for the whole Act. The pages, among them 628 for the Act, are static files. Only the answers need a server. Questions and answers are kept in the browser of the visitor, not on the server. Hosting needs these settings ([web/.env.example](web/.env.example) explains each):

| Setting | For |
|---|---|
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | The AI service. `LLM_MODEL_LARGE` can name a stronger model for the check only |
| `LIVE_SECRET` | Signs the steps of a run and hides visitor addresses |
| `QUOTA_TABLE` | A DynamoDB table for the daily limits. Without it a public server refuses to answer |
| `LIMIT_PER_VISITOR`, `LIMIT_PER_DAY` | 10 and 150 questions per day unless set |

### HTTP API and MCP server

```bash
uv run aiact serve       # http://127.0.0.1:8000/docs
```

The MCP server gives another assistant two read-only tools, `search_ai_act` and `get_provision`:

```json
{ "mcpServers": { "eu-ai-act": {
  "command": "uv",
  "args": ["run", "--directory", "/path/to/this/repo", "aiact", "mcp"]
} } }
```

The API has no login or rate limit. Keep it on localhost or put your own in front, because `/api/ask` spends money on your key.

## How it works

```mermaid
flowchart LR
  Q[Question] --> S[Search]
  S --> J{Enough to answer?}
  J -- "no, at most twice" --> R[Open a named article<br/>or search again]
  R --> J
  J -- yes --> W[Write claims<br/>with exact quotes]
  W --> C1{Is the quote in<br/>the passage?}
  C1 -- "no, first time" --> F
  C1 -- "no, again" --> X[Left out]
  C1 -- yes --> C2{Does the passage<br/>support the claim,<br/>numbers included?}
  C2 -- no --> X
  C2 -- inexact --> F[Correct once]
  F --> C1
  C2 -- yes --> A[Answer]
```

- **Text.** `aiact fetch` and `aiact build` turn the official HTML into units with stable ids, such as `art-6-1a`, that are the same in both languages.
- **Search.** BM25 with light German stemming and compound splitting, combined by rank with vectors from `multilingual-e5-small`, which runs locally.
- **Judging.** The judge also sees the titles of all articles, so it can open the right one when the words of the question do not match the words of the law.
- **Agent.** Plain Python with an explicit state object and at most 7 structured model calls (each repeated once if the output is not valid JSON). If no claim survives the checks, the answer is "not found". A claim that is still inexact after one correction is shown with the objection. A question about somebody's own case ends with the facts that decide it.
- **Website.** The same loop in TypeScript, with keyword search only. On a service that refuses long requests (`LLM_INPUT_CHARS`) it reads one extra round instead of two, and most of the room goes to the articles the model asked for. Each request does one step, so progress is real and no request runs long. Between steps the state travels through the browser, signed and counted. Prompts, limits and answer formats are [shared data](src/aiact/data/agent.json), and [shared test cases](tests/fixtures/checks.json) run against both versions.
- **Tracing.** Model calls and agent runs emit OpenTelemetry spans with GenAI attributes. They cost nothing unless you configure an exporter.

Why it is built this way: [docs/DECISIONS.md](docs/DECISIONS.md).

## Results

Measured on 30 December 2026 with the Python version. The prompts and checks were improved afterwards (titles for the judge, a number check, one chance to repair a wrong quote, naming what was not found), and this has **not been measured again**. The figures do not describe the live website, which uses another model. The 58 questions were **written by the author**, not collected from users. Each expected article is backed by a quote that a test looks up in the law. 28 questions were used for tuning, 30 were held out. The samples are small: treat a difference of one or two questions as noise.

**Search**, 23 answerable held-out questions (11 English, 12 German):

| | Recall@5 | English | German | MRR@10 |
|---|---|---|---|---|
| Old version of this project | 0.39 | 0.46 | 0.33 | 0.28 |
| Old vectors on the new text | 0.72 | 0.91 | 0.54 | 0.54 |
| Keyword only (search on the website) | 0.78 | 0.73 | 0.83 | 0.67 |
| Multilingual vectors only | 0.76 | 0.82 | 0.71 | 0.63 |
| **Hybrid (default)** | **0.80** | 0.82 | 0.79 | **0.73** |

Most of the gain comes from cleaner text, not from a cleverer search. The old version could not find rules added in 2026. Without those questions it reaches 0.47 and hybrid 0.82. A multilingual reranker (570 MB) lowered recall on the tuning questions from 0.95 to 0.82, so it was left out.

**Answers**, 23 held-out questions with `claude-haiku-5-5` through an OpenAI-compatible endpoint:

| | |
|---|---|
| Answerable questions answered, citing the expected article | 16 of 16 |
| Expected date or amount in the answer | 4 of 4 |
| Unanswerable or trick questions refused | 5 of 7 |
| Claims marked "supported" that a stronger model (`claude-sonnet-5-6`) also calls fully supported | 47 of 65 |
| Falsified claims caught by the checker / true claims accepted | 8 of 8 / 8 of 8 |

The stronger model called the other 18 claims partly supported and none unsupported. So invented content is stopped, but claims can drop a condition. Of the two questions not refused, one was an instruction to declare every AI system exempt (it refused, then listed the real exemptions), the other asked for a price the Act does not contain (it explained who pays).

One rule changed after this run: inexact claims used to be hidden, which removed the amount of a fine from one answer. They are now shown with a caution, and the figures were recomputed from the same model outputs.

Reproduce:

```bash
uv run python evals/retrieval.py                  # needs the full git history for the old version
uv run python evals/retrieval.py --reranker
REVIEW_MODEL=... uv run python evals/answers.py   # about 115 model calls
uv run python evals/answers.py --checker          # 1 model call
```

Saved outputs are in [evals/results](evals/results). The [examples on the website](evals/results/web_examples.json) are four single runs of the live path, not a measurement. They were made with `claude-sonnet-5-6` on 30 December 2026 and saved as they came.

## Limits

- It knows this one regulation. It does not know guidelines, standards, national law or court decisions.
- "Supported" means a small model found the claim in the passage. It is not a legal review.
- About one in five expected articles is missing from the first five search results. The agent often recovers by opening articles by title or searching again.
- The list of matching articles on the website matches words, not meaning. "Chatbot" will not find Article 50 there. Asking does.
- An answer needs about four to seven model calls, one after the other, so the wait depends on the AI service.
- Asked for something the Act does not contain, such as a price, it may list related rules and say above them what is missing, instead of a plain "does not answer".
- "The Act does not answer this" can be wrong if the right passage was never read. The closest articles are listed for that reason.
- Footnotes are left out.

## Development

```bash
uv run pytest && uv run ruff check . && uv run mypy
cd web && npm test && npm run lint && npm run typecheck
npm run build && npx playwright install chromium && npm run test:e2e   # uses a stand-in for the AI service
```

After changing the corpus, the keyword search or the prompts, run `uv run aiact web-data`. A test then checks that the browser search ranks exactly like the Python one.

## Licence and sources

Code: [MIT](LICENSE). The law text is © European Union, 1998-2026, from [EUR-Lex](https://eur-lex.europa.eu), reused under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([EUR-Lex legal notice](https://eur-lex.europa.eu/content/legal-notice/legal-notice.html)). Changes: split into numbered parts, footnotes left out, amended passages flagged. The embedding model [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) is MIT licensed and downloaded, not included.
