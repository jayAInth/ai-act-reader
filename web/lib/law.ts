// The law itself. Imported only by server components, so it is rendered into the pages
// at build time and never sent to the browser as data.
import de from "@/data/de.json";
import en from "@/data/en.json";
import type { Lang } from "./search";

export type Line = {
  depth: number;
  marker: string;
  text: string;
  amended?: boolean;
  deleted?: boolean;
  heading?: boolean;
};
export type Unit = { id: string; label: string; lines: Line[]; split?: boolean };
export type Provision = {
  id: string;
  kind: "article" | "annex" | "recital";
  number: string;
  title: string;
  chapter: string;
  section: string;
  amended: boolean;
  units: Unit[];
};

const corpora: Record<Lang, Provision[]> = {
  en: en.provisions as Provision[],
  de: de.provisions as Provision[],
};
const byId = {
  en: new Map(corpora.en.map((p) => [p.id, p])),
  de: new Map(corpora.de.map((p) => [p.id, p])),
};

export const LANGS: Lang[] = ["en", "de"];
export const sources = en.sources;

const NAMES = {
  en: { article: "Article", annex: "Annex", recital: "Recital" },
  de: { article: "Artikel", annex: "Anhang", recital: "Erwägungsgrund" },
};

export const provisions = (lang: Lang) => corpora[lang];
export const provision = (lang: Lang, id: string) => byId[lang].get(id);
export const nameOf = (p: Provision, lang: Lang) => `${NAMES[lang][p.kind]} ${p.number}`;

// The Official Journal prints chapter titles in capitals. These are the same words in normal
// case, for menus. (German capitals cannot be converted back by a rule.)
const CHAPTERS: Record<Lang, Record<string, string>> = {
  en: {
    I: "General provisions",
    II: "Prohibited AI practices",
    III: "High-risk AI systems",
    IV: "Transparency obligations",
    V: "General-purpose AI models",
    VI: "Support for innovation",
    VII: "Governance",
    VIII: "EU database",
    IX: "Monitoring and market surveillance",
    X: "Codes of conduct and guidelines",
    XI: "Delegated powers",
    XII: "Penalties",
    XIII: "Final provisions",
  },
  de: {
    I: "Allgemeine Bestimmungen",
    II: "Verbotene Praktiken",
    III: "Hochrisiko-KI-Systeme",
    IV: "Transparenzpflichten",
    V: "KI-Modelle mit allgemeinem Verwendungszweck",
    VI: "Innovationsförderung",
    VII: "Governance",
    VIII: "EU-Datenbank",
    IX: "Beobachtung und Marktüberwachung",
    X: "Verhaltenskodizes und Leitlinien",
    XI: "Befugnisübertragung",
    XII: "Sanktionen",
    XIII: "Schlussbestimmungen",
  },
};

export type Group = { key: string; label: string; items: { id: string; name: string; title: string; amended: boolean }[] };

/** The table of contents: chapters, then annexes, then recitals. */
export function contents(lang: Lang): Group[] {
  const word = { en: "Chapter", de: "Kapitel" }[lang];
  const groups = new Map<string, Group>();
  for (const p of corpora[lang]) {
    const chapter = p.chapter.split(":")[0]?.split(" ")[1] ?? "";
    const key = p.kind === "article" ? chapter : p.kind;
    const label =
      p.kind === "article"
        ? `${word} ${chapter}: ${CHAPTERS[lang][chapter] ?? ""}`
        : p.kind === "annex"
          ? { en: "Annexes", de: "Anhänge" }[lang]
          : { en: "Recitals", de: "Erwägungsgründe" }[lang];
    const group = groups.get(key) ?? { key, label, items: [] };
    group.items.push({ id: p.id, name: nameOf(p, lang), title: p.title, amended: p.amended });
    groups.set(key, group);
  }
  return [...groups.values()];
}

export function sourceLink(p: Provision, lang: Lang): { date: string; href: string } {
  const part = p.kind === "recital" ? sources.recitals : sources.enacting_terms;
  return {
    date: part.version_date,
    href: `https://eur-lex.europa.eu/legal-content/${lang.toUpperCase()}/TXT/?uri=CELEX:${part.celex}`,
  };
}

/** Passage ids for the lines of a unit, so that search results can link to a single point. */
export function anchors(unit: Unit): (string | undefined)[] {
  if (!unit.split) return unit.lines.map(() => undefined);
  const base = Math.min(...unit.lines.map((x) => x.depth));
  const seen = new Set<string>();
  let paragraph = 0;
  return unit.lines.map((line) => {
    if (line.depth === base) {
      paragraph += 1;
      return paragraph === 1 ? undefined : `${unit.id}-s${paragraph}`;
    }
    if (line.depth !== base + 1 || !line.marker) return undefined;
    let suffix = `-${line.marker.replace(/[^0-9a-zA-Z.]/g, "").replace(/\.+$/, "")}`;
    if (seen.has(suffix)) suffix = `-s${paragraph}${suffix}`;
    seen.add(suffix);
    return unit.id + suffix;
  });
}
