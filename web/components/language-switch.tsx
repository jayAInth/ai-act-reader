import Link from "next/link";
import { LANGS, type Lang } from "@/lib/search";

/** The same page in the other language. */
export const LanguageSwitch = ({ lang, path }: { lang: Lang; path: string }) => (
  <nav className="segments text" aria-label={lang === "de" ? "Sprache" : "Language"}>
    {LANGS.map((l) => (
      <Link key={l} href={`/${l}/${path}`} lang={l} hrefLang={l} prefetch={false} aria-current={l === lang ? "true" : undefined}>
        {l === "en" ? "English" : "Deutsch"}
      </Link>
    ))}
  </nav>
);
