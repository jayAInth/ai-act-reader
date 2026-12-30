// Names and titles of everything in the Act. Small enough for the browser: the chapter tree,
// the source cards and the breadcrumb use it on every page.
import data from "@/data/contents.json";
import type { Lang } from "./search";

type Row = [id: string, title: string, chapter: string, section: string, amended: 0 | 1];
export type Item = { id: string; name: string; title: string; section: string; amended: boolean };
export type Group = { key: string; name: string; title: string; range: string; items: Item[] };

const NAMES = {
  en: { art: "Article", anx: "Annex", rec: "Recital" },
  de: { art: "Artikel", anx: "Anhang", rec: "Erwägungsgrund" },
};
type Kind = keyof typeof NAMES.en;
const kindOf = (id: string) => id.slice(0, 3) as Kind;

/** "art-6" -> "Article 6" */
export const nameOf = (id: string, lang: Lang) => `${NAMES[lang][kindOf(id)]} ${id.slice(4)}`;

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

const OTHER = {
  en: { anx: "Annexes", rec: "Recitals", chapter: "Chapter", short: "Art." },
  de: { anx: "Anhänge", rec: "Erwägungsgründe", chapter: "Kapitel", short: "Art." },
};

function build(lang: Lang): Group[] {
  const words = OTHER[lang];
  const groups = new Map<string, Group>();
  for (const [id, title, chapter, section, amended] of data[lang] as Row[]) {
    const kind = kindOf(id);
    const key = kind === "art" ? chapter : kind;
    const group = groups.get(key) ?? {
      key,
      name: kind === "art" ? `${words.chapter} ${chapter}` : "",
      title: kind === "art" ? (CHAPTERS[lang][chapter] ?? "") : words[kind],
      range: "",
      items: [],
    };
    group.items.push({ id, name: nameOf(id, lang), title, section, amended: amended === 1 });
    groups.set(key, group);
  }
  for (const group of groups.values()) {
    const [first, last] = [group.items[0]!.id.slice(4), group.items.at(-1)!.id.slice(4)];
    const range = first === last ? first : `${first}-${last}`;
    group.range = group.name ? `${words.short} ${range}` : range;
  }
  return [...groups.values()];
}

const built: Partial<Record<Lang, Group[]>> = {};
/** The table of contents: chapters, then annexes, then recitals. */
export const contents = (lang: Lang): Group[] => (built[lang] ??= build(lang));

const titles = {
  en: new Map((data.en as Row[]).map((r) => [r[0], r[1]])),
  de: new Map((data.de as Row[]).map((r) => [r[0], r[1]])),
};
export const titleOf = (id: string, lang: Lang) => titles[lang].get(id) ?? "";
