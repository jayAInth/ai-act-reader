// The law itself. Imported only by server components, so it is rendered into the pages
// at build time and never sent to the browser as data.
import de from "@/data/de.json";
import en from "@/data/en.json";
import { LANGS, type Lang } from "./search";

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

export { LANGS };
export const sources = en.sources;

export const provisions = (lang: Lang) => corpora[lang];
export const provision = (lang: Lang, id: string) => byId[lang].get(id);

export { contents, nameOf } from "./contents";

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
