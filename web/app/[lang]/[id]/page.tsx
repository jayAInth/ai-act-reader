import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Fragment, type CSSProperties, type ReactNode } from "react";
import { Toc } from "@/components/toc";
import { longDate } from "@/lib/format";
import {
  LANGS,
  type Line,
  type Unit,
  anchors,
  contents,
  nameOf,
  provision,
  provisions,
  sourceLink,
} from "@/lib/law";
import { type Lang, references } from "@/lib/search";

type Props = { params: Promise<{ lang: string; id: string }> };

export const dynamicParams = false;

export function generateStaticParams() {
  return LANGS.flatMap((lang) => provisions(lang).map((p) => ({ lang, id: p.id })));
}

async function read(params: Props["params"]) {
  const { lang, id } = await params;
  if (lang !== "en" && lang !== "de") notFound();
  const found = provision(lang, id);
  if (!found) notFound();
  return { lang: lang as Lang, found };
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { lang, found } = await read(params);
  const name = nameOf(found, lang);
  return { title: found.title ? `${name}: ${found.title}` : name };
}

const TEXT = {
  en: { changed: "Changed by Regulation (EU) 2026/1744", deleted: "Deleted in 2026", previous: "Previous", next: "Next", contents: "Contents", source: "Source: EUR-Lex, text of" },
  de: { changed: "Geändert durch die Verordnung (EU) 2026/1744", deleted: "2026 gestrichen", previous: "Zurück", next: "Weiter", contents: "Inhalt", source: "Quelle: EUR-Lex, Fassung vom" },
};

export default async function Page({ params }: Props) {
  const { lang, found } = await read(params);
  const all = provisions(lang);
  const at = all.indexOf(found);
  const [previous, next] = [all[at - 1], all[at + 1]];
  const source = sourceLink(found, lang);
  const text = TEXT[lang];
  const date = longDate(source.date, lang === "de" ? "de-DE" : "en-GB");
  const groups = contents(lang);
  const toc = <Toc groups={groups} lang={lang} current={found.id} />;
  const chapter = groups.find((g) => g.items.some((x) => x.id === found.id))?.label;

  return (
    <div className="reader">
      <article lang={lang}>
        <header className="law-head">
          <p className="crumb">
            {[chapter, found.section.split(": ")[1]].filter(Boolean).join(" / ")}
          </p>
          <h1 className="title">
            {nameOf(found, lang)}
            {found.title && (
              <>
                <br />
                {found.title}
              </>
            )}
          </h1>
          <div className="row">
            <nav className="toggle" aria-label="Language">
              {LANGS.map((l) => (
                <Link
                  key={l}
                  href={`/${l}/${found.id}/`}
                  hrefLang={l}
                  aria-current={l === lang ? "true" : undefined}
                >
                  {{ en: "English", de: "Deutsch" }[l]}
                </Link>
              ))}
            </nav>
            {found.amended && <p className="legend">{text.changed}</p>}
          </div>
        </header>
        <div className="law">
          {found.units.map((unit) => (
            <UnitView key={unit.id} unit={unit} lang={lang} self={found.id} deleted={text.deleted} />
          ))}
        </div>
        <p className="where" style={{ marginTop: "1.5rem" }}>
          <a href={source.href}>
            {text.source} {date}
          </a>
        </p>
        <nav className="pager" aria-label="Pages">
          {previous ? (
            <Link href={`/${lang}/${previous.id}/`}>
              {text.previous}: {nameOf(previous, lang)}
            </Link>
          ) : (
            <span />
          )}
          {next && (
            <Link href={`/${lang}/${next.id}/`}>
              {text.next}: {nameOf(next, lang)}
            </Link>
          )}
        </nav>
      </article>
      <aside aria-label={text.contents}>{toc}</aside>
    </div>
  );
}

type UnitProps = { unit: Unit; lang: Lang; self: string; deleted: string };

function UnitView({ unit, lang, self, deleted }: UnitProps) {
  const ids = anchors(unit);
  const numbered = unit.lines.some((x) => x.marker && x.depth === 0);
  const allNew = unit.lines.every((x) => x.amended);
  return (
    <div id={unit.id} className={allNew ? "unit new" : "unit"}>
      {unit.lines.map((line, i) => (
        <LineView
          // Lines are fixed at build time, so the position is a stable key.
          key={i}
          line={line}
          id={ids[i]}
          target={ids[i] ?? (i === 0 ? unit.id : undefined)}
          lang={lang}
          self={self}
          deleted={deleted}
          marked={Boolean(line.amended) && !allNew}
          under={numbered}
        />
      ))}
    </div>
  );
}

function LineView(props: {
  line: Line;
  id?: string;
  target?: string;
  lang: Lang;
  self: string;
  deleted: string;
  marked: boolean;
  under: boolean;
}) {
  const { line, id, target, lang, self, deleted, marked, under } = props;
  const classes = [
    "line",
    line.marker ? "" : "plain",
    !line.marker && under ? "under" : "",
    line.heading ? "head" : "",
    marked ? "new" : "",
  ];
  return (
    <div
      id={id}
      className={classes.filter(Boolean).join(" ")}
      style={{ "--depth": line.depth } as CSSProperties}
    >
      {line.marker && (
        <span className="m">{target ? <a href={`#${target}`}>{line.marker}</a> : line.marker}</span>
      )}
      {line.deleted ? (
        <span className="gone">[{deleted}]</span>
      ) : (
        <span>{withLinks(line.text, lang, self)}</span>
      )}
    </div>
  );
}

/** Turn "Article 6" into a link, but not when the text means another law. */
function withLinks(text: string, lang: Lang, self: string): ReactNode {
  const parts: ReactNode[] = [];
  let last = 0;
  for (const { id, start, end } of references(text)) {
    const after = text.slice(end, end + 60);
    const foreign =
      /^[^,;.]{0,45}?\b(of|der|des|to|zur|zu)\b\s+(the\s+)?(Annex to\s+)?(Regulation|Directive|Decision|Recommendation|Verordnung|Richtlinie|Beschluss|Empfehlung|TFEU|TEU|AEUV|EUV|Charter|Charta)/.test(
        after,
      ) || /^\)?[^,;.]{0,14}\s(TFEU|TEU|AEUV|EUV)\b/.test(after);
    if (foreign || id === self || !provision(lang, id)) continue;
    parts.push(
      <Fragment key={start}>
        {text.slice(last, start)}
        <Link href={`/${lang}/${id}/`} prefetch={false}>
          {text.slice(start, end)}
        </Link>
      </Fragment>,
    );
    last = end;
  }
  return [...parts, text.slice(last)];
}
