import { Home } from "@/components/home";
import { examples } from "@/lib/answers";
import { lawVersion } from "@/lib/version";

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
