import type { Metadata } from "next";
import Link from "next/link";
import { sourcesOf } from "@/lib/ask/text";
import { examples } from "@/lib/answers";
import { longDate } from "@/lib/format";

/** AWS Amplify answers in-app navigation to ready-made pages with a full page, so the browser reloads and loses unsaved work. */
export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Examples",
  description: "Finished answers about the EU AI Act, with the law text behind every statement.",
};

export default function Page() {
  return (
    <main id="main" className="page" tabIndex={-1}>
      <h1>Examples</h1>
      <p className="soft">
        Asked in this app on {longDate(examples.date)} and saved as they came, including the weak
        spots.
      </p>
      <ul className="gallery">
        {examples.answers.map(({ slug, answer }) => (
          <li key={slug}>
            <Link href={`/examples/${slug}/`}>
              <b lang={answer.language}>{answer.question}</b>
              <span lang={answer.language}>{answer.claims[0]?.text ?? answer.not_covered}</span>
              <small>
                {answer.status === "not_found"
                  ? "The Act does not answer this"
                  : `${sourcesOf(answer).length} sources`}
                {" · "}
                {answer.language === "de" ? "German" : "English"}
              </small>
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
