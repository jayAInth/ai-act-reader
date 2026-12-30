import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { LanguageSwitch } from "@/components/language-switch";
import { contents } from "@/lib/contents";
import type { Lang } from "@/lib/search";
import { lawVersion } from "@/lib/version";

type Props = { params: Promise<{ lang: string }> };
const TEXT = {
  en: { title: "The EU AI Act", about: "Regulation (EU) 2024/1689, consolidated text of", changed: "Changed 2026" },
  de: { title: "Die KI-Verordnung", about: "Verordnung (EU) 2024/1689, konsolidierte Fassung vom", changed: "2026 geändert" },
};

async function language(params: Props["params"]): Promise<Lang> {
  const { lang } = await params;
  return lang === "en" || lang === "de" ? lang : notFound();
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const lang = await language(params);
  return {
    title: TEXT[lang].title,
    alternates: { canonical: `/${lang}/`, languages: { en: "/en/", de: "/de/" } },
  };
}

/** Everything in the Act on one page, for browsing and for search engines. */
export default async function Page({ params }: Props) {
  const lang = await language(params);
  const text = TEXT[lang];
  return (
    <main id="main" className="law-page" tabIndex={-1} lang={lang}>
      <div className="crumbs">
        <span>{text.title}</span>
        <LanguageSwitch lang={lang} path="" />
      </div>
      <h1>{text.title}</h1>
      <p className="soft">
        {text.about} {lang === "de" ? "27. Juli 2026" : lawVersion}
      </p>
      {contents(lang).map((group) => (
        <section className="overview" key={group.key} id={group.key}>
          <h2>
            {group.name && <small>{group.name}</small>} {group.title}
          </h2>
          <ul className={group.key === "rec" ? "numbers" : undefined}>
            {group.items.map((x) => (
              <li key={x.id}>
                <Link href={`/${lang}/${x.id}/`} prefetch={false}>
                  {group.key === "rec" ? (
                    <span aria-label={x.name}>{x.id.slice(4)}</span>
                  ) : (
                    <>
                      <b>{x.name}</b> <span>{x.title}</span>
                      {x.amended && <i className="badge">{text.changed}</i>}
                    </>
                  )}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </main>
  );
}
