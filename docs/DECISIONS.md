# Engineering decisions

## 1. Use the amended text, and take recitals from the original

**Why.** The Act was amended in July 2026. The original says high-risk rules start in August 2026, the current text says December 2027 or August 2028. For a compliance question that is the difference between right and wrong. The consolidated version has no recitals, so those come from the 2024 Official Journal, and every provision shows which text it is from.

**Rejected.** Keeping the 2024 text with a disclaimer. Applying the amendments ourselves: error-prone, and the Publications Office already does it.

**Cost.** The text ages. `aiact fetch` compares file hashes and stops if the source changed, so an update is a decision, not an accident. It does not notice a newer consolidated version, because that has a new number. Someone has to look.

## 2. Parse the structure instead of cutting by length

**Why.** Lawyers cite "Article 5(1), point (f)". If the retrieval unit is the citation unit, a citation cannot drift. It also explains most of the search gain: the old embedding model alone went from 0.39 to 0.72 recall on the new text.

**Rejected.** Fixed-size chunks with overlap. They cut across paragraphs, repeat text and need a guess to turn a chunk back into a citation.

**What went wrong on the way.** Comparing the parsed text with the source found a German date that lost its day ("2. August 2028" looks like list item 2). Reading the articles showed the compute threshold as 1025 instead of 10²⁵. Both have tests.

## 3. Keyword search and vectors, combined by rank

**Why.** Users write "chatbot", the law writes "AI systems intended to interact directly with natural persons". Users also write "Annex IV" and "Reallabor", where exact words win. Ranks can be combined without making the two kinds of score comparable. A named article always comes first.

**Rejected.** A vector database: 1,199 passages per language are a 2 MB matrix, and one multiplication is fast enough. A reranker: it lowered recall on the tuning questions. Larger embedding models: one was tried on the tuning questions without a clear gain for five times the download.

**Honest note.** The keyword weight (0.3) was chosen on 22 questions. The held-out gain of hybrid over keyword search alone is small.

## 4. A bounded loop in plain Python

**Why.** The control flow is one loop and one correction. Written out, it can be read in a minute, tested with a scripted model, and it has a hard upper limit of model calls. The judge may open a provision by id, because legal texts refer to each other ("as listed in Annex III").

**Rejected.** An agent framework: more dependency than logic here. Free tool use: harder to bound and to test.

## 5. Check quotes with code first, meaning with a model second

**Why.** Whether a quote is in the law is a string comparison. It costs nothing and cannot be talked out of its result. Only claims that pass go to a second model call that sees the claim and the passage but not the question or the draft, so it cannot be steered by either.

**Added later.** Code also looks up every number of a claim in its passage, because a wrong date or amount does the most harm. A wrong quote gets one correction, because it is often only a copying slip, and leaving the statement out could hide an exception that matters.

**Rejected.** A confidence percentage from the model, as in the old version. It was a number without a meaning.

**Limit.** A small checker is more generous than a strong one: a stronger model fully agreed with 47 of 65 claims and found a missing condition in most of the rest. The website can use a stronger model only for checking (`LLM_MODEL_LARGE`).

## 6. Show inexact claims with the objection

**Why.** The first version hid everything that was not fully supported. In one held-out answer that removed the sentence with the amount of the fine and kept the details around it, which misleads more than a flagged sentence. Unsupported claims and false quotes are still left out, and listed.

**Rejected.** Correcting until the checker is satisfied. It costs more and pushes claims towards copying the law word for word.

## 7. The website runs the loop itself, one step per request

**Why.** A stranger should get an answer without installing anything. A full answer takes four to seven model calls and can pass a minute, but the host ends a request after 60 seconds and allows no work after the response. So every request does one model call and returns the state, signed, for the next one. This gives real progress, makes Stop and Continue simple and needs no storage. Only the first request counts against the daily limit.

**Cost.** A signed token could be sent again, so follow-up steps are also counted per run, at most ten. The loop exists twice, in Python and TypeScript. Prompts, limits and answer formats are one shared file, the code checks share their test cases, and the search ranking is compared on all 58 questions.

**Rejected.** Running the Python server beside the website: a second service to host and secure. A job queue: more parts than this needs. An open proxy to the model with the prompts in the browser: anyone could use the key for anything.

## 8. Search while typing stays in the browser

**Why.** It is instant, free and sends nothing, and often it is all that is needed. The server uses the same keyword search on the same data. Vectors would need a 118 MB model per visitor or per server start. The titles of all articles, given to the judge, make up for part of the gap.

**Rejected.** Hybrid search on the server: a slow cold start for a small measured gain.

## 9. Treat the question as untrusted

**Why.** Questions can contain instructions. They cannot close their own tag in the prompt, the model has no tools with side effects, and an answer only reaches the user as claims with real quotes. In the evaluation, an instruction to declare all AI systems exempt was refused.

**Rejected.** A separate injection filter. With nothing to steal and nothing to trigger, it would add false alarms and little safety.

## 10. Look and work like tools people already know

**Why.** An earlier version set each statement beside its source, like a book with margin notes. It was exact and tiring: eight statements became eight blocks. Now the answer is running text with numbered sources, as in search assistants, and the Act has a chapter tree, as in online law readers. Nobody has to learn it. The quote is still one hover or tap away, and "not exact" stands on the sentence itself.

**Cost.** The quote is no longer always in view, so a hasty reader sees it less. The numbers, the cards above the answer and the panel have to make up for that.

**Rejected.** Suggested questions written by the model: they could point to things the Act does not contain. The suggestions follow a fixed pattern with articles from the answer.

## 11. Another model takes over when one is full

The public site runs on free plans, which allow few requests a day and a minute. The server therefore has an ordered list of models. When one is full, down, too slow or refuses a text, the next one gets the same request, and a full model is skipped until it says it has room again. If all are full for only a few seconds, the server waits. If they are full for hours, the visitor reads that today's free requests are used up, and the saved examples still work.

The order matters, because the first model that is free answers. Tried on real questions, one small model without a thinking step often said "not found" although the right article was in front of it, and once called a banned practice only high-risk. It is not used here. A strong model chooses the articles and writes, a smaller one checks.

Rejected: a paid plan, because this is a demo without a budget; and a gateway service in between, because the rule is about 60 lines and needs no further account.
