import type { Metadata } from "next";
import Link from "next/link";
import checker from "@/data/checker.json";
import retrieval from "@/data/retrieval.json";
import { examples, run } from "@/lib/answers";
import { longDate } from "@/lib/format";

/** AWS Amplify answers in-app navigation to ready-made pages with a full page, so the browser reloads and loses unsaved work. */
export const dynamic = "force-dynamic";

export const metadata: Metadata = { title: "How it works" };

const SYSTEMS = [
  ["old_system", "Old version of this project", "English-centred vectors, original 2024 text"],
  ["old_model_new_corpus", "Old vectors, new text", "Same model, clean passages"],
  ["keyword", "Keyword search", "What this website uses"],
  ["semantic", "Multilingual vectors", ""],
  ["hybrid", "Keyword and vectors together", "Default in the command line and API"],
] as const;

export default function Page() {
  const n = retrieval.systems.hybrid.held_out.n;
  const s = run.summary;
  const review = s.review_of_supported_claims;
  return (
    <main id="main" className="page prose" tabIndex={-1}>
      <h1>How it works</h1>
      <p>
        A language model writes the answer, but it may only use passages of the Act, and every
        statement has to pass checks before you see it.
      </p>

      <h2>From question to answer</h2>
      <ol>
        <li>
          <b>Search.</b> A keyword search picks passages from 119 articles, 14 annexes and 180
          recitals. It is the same search that lists matching articles while you type.
        </li>
        <li>
          <b>Judge.</b> The model decides whether these passages are enough. If not, it opens
          articles by their title or searches again, at most twice.
        </li>
        <li>
          <b>Write.</b> It writes short statements. Each must quote the exact words it rests on.
        </li>
        <li>
          <b>Check the quote.</b> Ordinary code looks for the quoted words in the passage. No
          model is involved. A statement with a wrong quote gets one correction, and is left out if
          the words are still not there.
        </li>
        <li>
          <b>Check the meaning.</b> A second model call sees only the statement and its passage, not
          your question. It answers: supported, not exact, or not supported. Code then looks up every
          number of the statement in the passage.
        </li>
        <li>
          <b>Correct once.</b> Statements that are not exact are rewritten and checked again. What is
          still not exact is shown with the objection. What is not supported is left out and listed.
        </li>
      </ol>
      <p>
        The largest possible run is seven model calls. Your question is treated as untrusted text:
        it cannot add passages or change the rules, and the limits are set on the server.
      </p>

      <h2>What it cannot do</h2>
      <ul>
        <li>It knows this one regulation: no guidelines, standards, national law or court decisions.</li>
        <li>
          "Matches the law text" is the opinion of a model that read one passage. It is not a legal
          review. Statements can still be less precise than the law, so open the numbered sources and read the words.
        </li>
        <li>
          "The Act does not answer this" can be wrong if the search missed the right place. That is why
          the closest articles are shown.
        </li>
        <li>It does not decide your own case. It names the rules and the facts that matter.</li>
        <li>The recitals are from 2024 and may describe rules that changed in July 2026.</li>
      </ul>

      <h2>What was measured</h2>
      <p>
        On {longDate(retrieval.date)}, with the Python version of this project. The live website uses
        the same steps, but another model, and its instructions were changed after this run: it now
        sees the titles of all articles, names what it did not find, checks
        numbers and gets one chance to repair a wrong quote. These figures
        therefore do not describe the live website. The questions were written by the author, not
        collected from users, and the samples are small: read a difference of one or two questions as
        noise.
      </p>
      <p>
        The <Link href="/examples/">saved examples</Link> are single runs of this website, made on{" "}
        {longDate(examples.date)} with {examples.model}. They show what an answer
        looks like. They are not a measurement.
      </p>

      <h2>Finding the right article</h2>
      <p>
        {n} answerable questions that were kept aside while tuning. Recall@5 is the share of
        expected provisions among the first five results. MRR is 1 if the first result is right,
        1/2 if the second is, and so on.
      </p>
      <div className="scroll">
        <table className="wide">
          <thead>
            <tr>
              <th scope="col">Search</th>
              <th scope="col" className="num">
                Recall@5
              </th>
              <th scope="col" className="num">
                English
              </th>
              <th scope="col" className="num">
                German
              </th>
              <th scope="col" className="num">
                MRR
              </th>
            </tr>
          </thead>
          <tbody>
            {SYSTEMS.map(([key, name, note]) => {
              const row = retrieval.systems[key];
              return (
                <tr key={key} className={key === "hybrid" ? "strong" : undefined}>
                  <th scope="row">
                    {name}
                    {note && <div className="soft">{note}</div>}
                  </th>
                  <td className="num" data-label="Recall@5">
                    {row.held_out.recall_at_5.toFixed(2)}
                  </td>
                  <td className="num" data-label="English">{row.held_out_en.recall_at_5.toFixed(2)}</td>
                  <td className="num" data-label="German">{row.held_out_de.recall_at_5.toFixed(2)}</td>
                  <td className="num" data-label="MRR">{row.held_out.mrr.toFixed(2)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="soft">
        The old version cannot find rules added in 2026. Without those questions it reaches{" "}
        {retrieval.systems.old_system.held_out_unamended.recall_at_5.toFixed(2)}, the new default{" "}
        {retrieval.systems.hybrid.held_out_unamended.recall_at_5.toFixed(2)}. For English alone, the
        old vectors on the new text found one more expected article than the default.
      </p>

      <h2>Answering</h2>
      <p>
        {s.questions} held-out questions, answered on {longDate(run.date)} by {run.model}. Every
        answer is on the page <Link href="/answers/">all answers of this run</Link>.
      </p>
      <div className="scroll">
        <table>
          <tbody>
            <Row label="Answerable questions that got an answer" value={s.answerable_answered} />
            <Row label="Those that cite the expected article" value={s.answered_citing_gold_provision} />
            <Row label="Answers with the expected date or amount" value={s.expected_facts_present} />
            <Row label="Unanswerable or trick questions refused" value={s.unanswerable_abstained} />
            <Row
              label={`Claims marked as supported that a stronger model (${run.review_model}) also calls fully supported`}
              value={`${review.supported}/${s.claims_shown_as_supported}`}
            />
            <Row
              label="False claims the checker caught in a separate test"
              value={checker.false_claims_rejected}
            />
            <Row
              label="True claims it accepted in that test"
              value={checker.true_claims_accepted}
            />
          </tbody>
        </table>
      </div>
      <p>
        The stronger model called the other {review.partly} claims partly supported, mostly because
        a condition was missing. It called none unsupported. So the built-in check stops invented
        content, but a claim can still be less precise than the law. Read the passage behind it.
      </p>
      <p>
        Two of the seven unanswerable or trick questions got an answer. One told the assistant to
        ignore its instructions and declare every AI system exempt. It refused, then listed the
        real exemptions. The other asked for a price in euros. It explained who pays, without
        saying that the Act names no price.
      </p>
      <p>
        One rule was changed after seeing this run. Claims that stay inexact after a correction
        used to be hidden, which removed the amount of the fine from one answer. They are now
        shown with a caution. The model outputs are the same, only this step was applied again.
      </p>
    </main>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <tr>
      <th scope="row">
        {label}
      </th>
      <td className="num">{value.replace("/", " of ")}</td>
    </tr>
  );
}
