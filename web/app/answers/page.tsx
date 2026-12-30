import type { Metadata } from "next";
import Link from "next/link";
import { Recorded } from "@/components/recorded";
import { answers, run } from "@/lib/answers";
import { longDate } from "@/lib/format";
import { lawVersion } from "@/lib/version";

/** AWS Amplify answers in-app navigation to ready-made pages with a full page, so the browser reloads and loses unsaved work. */
export const dynamic = "force-dynamic";

export const metadata: Metadata = { title: "Answers of the evaluation run" };

export default function Page() {
  return (
    <main id="main" className="page" tabIndex={-1}>
      <p className="crumbs">
        <Link href="/how-it-works/">How it works</Link>
      </p>
      <h1>All answers of the evaluation run</h1>
      <p className="soft">
        {answers.length} questions, answered on {longDate(run.date)} by {run.model} with the Python
        version of this project, not by this website. Nothing was left out, including the weak
        answers.
      </p>
      <Recorded
        answers={answers}
        version={lawVersion}
        origin={`Written by ${run.model} on ${longDate(run.date)}`}
      />
    </main>
  );
}
