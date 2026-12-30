import type { ReactNode } from "react";
import { Tree } from "@/components/tree";
import type { Lang } from "@/lib/search";

type Props = { children: ReactNode; params: Promise<{ lang: string }> };
export const dynamicParams = false;
export const generateStaticParams = () => [{ lang: "en" }, { lang: "de" }];

export default async function Layout({ children, params }: Props) {
  const { lang } = await params;
  return (
    <div className="reader">
      <Tree lang={lang as Lang} />
      {children}
    </div>
  );
}
