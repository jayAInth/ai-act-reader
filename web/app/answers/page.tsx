import type { Metadata } from "next";
import { Answers } from "@/components/answers";
import { answers, citedPassages, run } from "@/lib/answers";
import { longDate } from "@/lib/format";

export const metadata: Metadata = { title: "Recorded answers" };

export default function Page() {
  return (
    <>
      <h1 className="title">Answers, claim by claim</h1>
      <p className="lead" style={{ marginTop: "0.75rem" }}>
        Recorded on {longDate(run.date)} with {run.model}, not generated live. These are all{" "}
        {answers.length} answers from one evaluation run, including the weak ones. Under each claim
        is the passage it cites, with the quoted words marked, and the verdict of a second model
        call that saw only the claim and that passage.
      </p>
      <Answers answers={answers} passages={citedPassages()} />
    </>
  );
}
