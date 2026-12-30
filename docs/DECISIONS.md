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

**Rejected.** A confidence percentage from the model, as in the old version. It was a number without a meaning.

**Limit.** A small checker is more generous than a strong one: a stronger model fully agreed with 47 of 65 claims and found a missing condition in most of the rest. Using a stronger model only for checking is the obvious next step.

## 6. Show inexact claims with the objection

**Why.** The first version hid everything that was not fully supported. In one held-out answer that removed the sentence with the amount of the fine and kept the details around it, which misleads more than a flagged sentence. Unsupported claims and false quotes are still left out, and listed.

**Rejected.** Correcting until the checker is satisfied. It costs more and pushes claims towards copying the law word for word.

## 7. The website searches in the browser, with keywords only

**Why.** A public demo without a server has no running cost, no key to protect and sends no questions anywhere. The multilingual model would be a 118 MB download for each visitor, so the site says that it matches words only. The ranking is written twice, in Python and TypeScript, and a test compares both on all 58 questions.

**Rejected.** Compiling the Python to WebAssembly: a large download to avoid fewer than 300 lines. A hosted API: cost and abuse protection for a demo.

## 8. Treat the question as untrusted

**Why.** Questions can contain instructions. They cannot close their own tag in the prompt, the model has no tools with side effects, and an answer only reaches the user as claims with real quotes. In the evaluation, an instruction to declare all AI systems exempt was refused.

**Rejected.** A separate injection filter. With nothing to steal and nothing to trigger, it would add false alarms and little safety.
