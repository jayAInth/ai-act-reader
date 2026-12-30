import type { Metadata } from "next";
import Link from "next/link";
import checker from "@/data/checker.json";
import retrieval from "@/data/retrieval.json";
import { run } from "@/lib/answers";
import { longDate } from "@/lib/format";

export const metadata: Metadata = { title: "Evaluation" };

const SYSTEMS = [
  ["old_system", "Old version of this project", "English-centred vectors, original 2024 text"],
  ["old_model_new_corpus", "Old vectors, new text", "Same model, clean passages"],
  ["keyword", "Keyword search", "What this website runs"],
  ["semantic", "Multilingual vectors", ""],
  ["hybrid", "Keyword and vectors together", "Default in the command line and API"],
] as const;

export default function Page() {
  const n = retrieval.systems.hybrid.held_out.n;
  const s = run.summary;
  const review = s.review_of_supported_claims;
  return (
    <div className="prose">
      <h1 className="title">How well it works</h1>
      <p className="lead">
        Measured on {longDate(retrieval.date)}. The questions were written by the author of this
        project, not collected from users, and each expected article was checked against the text.
        The samples are small, so read differences of one or two questions as noise.
      </p>

      <h2>Finding the right article</h2>
      <p>
        {n} answerable questions that were kept aside while tuning. Recall@5 is the share of
        expected provisions among the first five results. MRR is 1 if the first result is right,
        1/2 if the second is, and so on.
      </p>
      <div className="scroll">
        <table>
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
                <tr key={key} className={key === "hybrid" ? "main" : undefined}>
                  <th scope="row" style={{ fontWeight: "inherit" }}>
                    {name}
                    {note && <div className="where">{note}</div>}
                  </th>
                  <td className="num">
                    <span className="bar" style={{ width: `${row.held_out.recall_at_5 * 5}rem` }} />
                    {row.held_out.recall_at_5.toFixed(2)}
                  </td>
                  <td className="num">{row.held_out_en.recall_at_5.toFixed(2)}</td>
                  <td className="num">{row.held_out_de.recall_at_5.toFixed(2)}</td>
                  <td className="num">{row.held_out.mrr.toFixed(2)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="where">
        The old version cannot find rules added in 2026. Without those questions it reaches{" "}
        {retrieval.systems.old_system.held_out_unamended.recall_at_5.toFixed(2)}, the new default{" "}
        {retrieval.systems.hybrid.held_out_unamended.recall_at_5.toFixed(2)}. For English alone, the
        old vectors on the new text found one more expected article than the default.
      </p>

      <h2>Answering</h2>
      <p>
        {s.questions} held-out questions, answered on {longDate(run.date)} by {run.model}. Every
        answer is on the <Link href="/answers/">answers page</Link>.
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
        content, but a claim can still be less precise than the law. Read the passage under it.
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
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <tr>
      <th scope="row" style={{ fontWeight: "inherit" }}>
        {label}
      </th>
      <td className="num">{value.replace("/", " of ")}</td>
    </tr>
  );
}
