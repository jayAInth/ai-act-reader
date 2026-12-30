import { ArrowLeft, ArrowRight, ChevronRight, Clock } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Fragment, type CSSProperties, type ReactNode } from "react";
import { LanguageSwitch } from "@/components/language-switch";
import { AskAboutArticle, MarkTarget, WayBack } from "@/components/reader-tools";
import { appliesFrom } from "@/lib/dates";
import { longDate } from "@/lib/format";
import {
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

// Made on the first visit, then cached. Building all 650 or so in advance creates more routing rules than the host accepts.
export const dynamicParams = true;
export const generateStaticParams = () => [];

async function read(params: Props["params"]) {
  const { lang, id } = await params;
  if (lang !== "en" && lang !== "de") notFound();
  const found = provision(lang, id);
  if (!found) notFound();
  return { lang: lang as Lang, found };
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { lang, found } = await read(params);
  const name = nameOf(found.id, lang);
  return {
    title: found.title ? `${name}: ${found.title}` : name,
    alternates: {
      canonical: `/${lang}/${found.id}/`,
      languages: { en: `/en/${found.id}/`, de: `/de/${found.id}/` },
    },
  };
}

const TEXT = {
  en: { overview: "The Act", changed: "Changed in July 2026: changed parts have a bar", deleted: "Deleted in 2026", previous: "Previous", next: "Next", source: "Source: EUR-Lex, text of", pages: "Previous and next" },
  de: { overview: "Die Verordnung", changed: "Im Juli 2026 geändert: geänderte Teile haben einen Balken", deleted: "2026 gestrichen", previous: "Zurück", next: "Weiter", source: "Quelle: EUR-Lex, Fassung vom", pages: "Zurück und weiter" },
};

export default async function Page({ params }: Props) {
  const { lang, found } = await read(params);
  const all = provisions(lang);
  const at = all.indexOf(found);
  const [previous, next] = [all[at - 1], all[at + 1]];
  const source = sourceLink(found, lang);
  const text = TEXT[lang];
  const date = longDate(source.date, lang === "de" ? "de-DE" : "en-GB");
  const chapter = contents(lang).find((g) => g.items.some((x) => x.id === found.id));
  const section = found.section.split(": ")[1];
  const from = appliesFrom(found, lang);
  const name = nameOf(found.id, lang);

  return (
    <main id="main" className="law-page" tabIndex={-1} lang={lang}>
      <MarkTarget />
      <WayBack />
      <div className="crumbs">
        <nav aria-label="Breadcrumb">
          <Link href={`/${lang}/`}>{text.overview}</Link>
          <ChevronRight aria-hidden="true" />
          <Link href={`/${lang}/#${chapter?.key}`}>
            {[chapter?.name, chapter?.title].filter(Boolean).join(": ")}
          </Link>
          {section && (
            <span className="section">
              <ChevronRight aria-hidden="true" />
              {section}
            </span>
          )}
        </nav>
        <LanguageSwitch lang={lang} path={`${found.id}/`} />
      </div>
      <h1>
        {name}
        {found.title && <span>{found.title}</span>}
      </h1>
      {(from || found.amended) && (
        <div className="facts">
          {from && (
            <p>
              <Clock aria-hidden="true" />
              <span>
                {from} (<Link href={`/${lang}/art-113/`}>{nameOf("art-113", lang)}</Link>)
              </span>
            </p>
          )}
          {found.amended && <p className="amended">{text.changed}</p>}
        </div>
      )}
      <div className="law">
        {found.units.map((unit) => (
          <UnitView key={unit.id} unit={unit} lang={lang} self={found.id} deleted={text.deleted} />
        ))}
      </div>
      <p className="source">
        <a href={source.href}>
          {text.source} {date}
        </a>
      </p>
      <nav className="pager" aria-label={text.pages}>
        {previous ? (
          <Link href={`/${lang}/${previous.id}/`}>
            <small>
              <ArrowLeft aria-hidden="true" /> {text.previous}
            </small>
            {nameOf(previous.id, lang)}
            {previous.title && <span>{previous.title}</span>}
          </Link>
        ) : (
          <span />
        )}
        {next && (
          <Link href={`/${lang}/${next.id}/`}>
            <small>
              {text.next} <ArrowRight aria-hidden="true" />
            </small>
            {nameOf(next.id, lang)}
            {next.title && <span>{next.title}</span>}
          </Link>
        )}
      </nav>
      <AskAboutArticle name={name} lang={lang} />
    </main>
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
    "line-text",
    line.marker ? "" : "plain",
    !line.marker && under ? "under-number" : "",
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
