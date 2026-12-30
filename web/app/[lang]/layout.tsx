import { notFound } from "next/navigation";
import type { ReactNode } from "react";
import { Tree } from "@/components/tree";
import type { Lang } from "@/lib/search";

type Props = { children: ReactNode; params: Promise<{ lang: string }> };
export const generateStaticParams = () => [{ lang: "en" }, { lang: "de" }];

export default async function Layout({ children, params }: Props) {
  const { lang } = await params;
  if (lang !== "en" && lang !== "de") notFound();
  return (
    <div className="reader">
      <Tree lang={lang as Lang} />
      {children}
    </div>
  );
}
