"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAsk } from "@/lib/ask/use-ask";
import { type Lang, references } from "@/lib/search";
import { Composer } from "./composer";

/** Marks the paragraph named in the address, also after a move inside the app. */
export function MarkTarget() {
  const path = usePathname();
  useEffect(() => {
    const mark = () => {
      for (const old of document.querySelectorAll(".target")) old.classList.remove("target");
      const found = document.getElementById(decodeURIComponent(window.location.hash.slice(1)));
      if (!found?.closest(".law")) return;
      found.classList.add("target");
      found.scrollIntoView({ block: "center" });
    };
    mark();
    window.addEventListener("hashchange", mark);
    return () => window.removeEventListener("hashchange", mark);
  }, [path]);
  return null;
}

/** Back to the answer that led here. */
export function WayBack() {
  const [way, setWay] = useState<string>();
  useEffect(() => {
    try {
      setWay(sessionStorage.getItem("aiact:back") ?? undefined);
    } catch {
      setWay(undefined);
    }
  }, []);
  return way ? (
    <Link href={way} className="way" lang="en" onClick={() => sessionStorage.removeItem("aiact:back")}>
      <ArrowLeft aria-hidden="true" /> Back to the answer
    </Link>
  ) : null;
}

/** A question about the article on the page. The article is named in the question itself. */
export function AskAboutArticle({ name, lang }: { name: string; lang: Lang }) {
  const [text, setText] = useState("");
  const { ask } = useAsk();
  const router = useRouter();
  return (
    <div className="dock reader-dock">
      <Composer
        size="small"
        shortcut={false}
        label={lang === "de" ? `Frage zu ${name}` : `Ask about ${name}`}
        placeholder={lang === "de" ? `Frage zu ${name} stellen` : `Ask about ${name}`}
        base={lang}
        text={text}
        onText={setText}
        onAsk={(question, language) => {
          const about = references(question).length ? question : `${question} (${name})`;
          const id = ask(about, language);
          if (id) router.push(`/?t=${id}`);
          return Boolean(id);
        }}
      />
    </div>
  );
}
