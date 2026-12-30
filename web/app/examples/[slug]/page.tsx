import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ExampleThread } from "@/components/example-thread";
import { examples } from "@/lib/answers";
import { longDate } from "@/lib/format";
import { lawVersion } from "@/lib/version";

type Props = { params: Promise<{ slug: string }> };
// Made on the first visit, like the article pages: ready-made pages lengthen a routing rule that the host limits.
export const generateStaticParams = () => [];

async function read(params: Props["params"]) {
  const { slug } = await params;
  return examples.answers.find((x) => x.slug === slug)?.answer ?? notFound();
}
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await read(params)).question };
}

export default async function Page({ params }: Props) {
  return (
    <ExampleThread
      answer={await read(params)}
      version={lawVersion}
      origin={`Saved answer, written by AI (${examples.model}) on ${longDate(examples.date)}`}
    />
  );
}
