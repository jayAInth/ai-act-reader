import { Home } from "@/components/home";
import { examples } from "@/lib/answers";
import { lawVersion } from "@/lib/version";

/** AWS Amplify answers in-app navigation to ready-made pages with a full page, so the browser reloads and loses unsaved work. */
export const dynamic = "force-dynamic";

export default function Page() {
  return (
    <Home
      version={lawVersion}
      examples={examples.answers.map(({ slug, answer }) => ({
        slug,
        question: answer.question,
        language: answer.language,
      }))}
    />
  );
}
