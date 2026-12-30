import type { Lang } from "./search";

const DATES = {
  en: {
    feb25: "2 February 2025",
    aug25: "2 August 2025",
    jul26: "27 July 2026",
    aug26: "2 August 2026",
    dec26: "2 December 2026",
    dec27: "2 December 2027",
    aug28: "2 August 2028",
  },
  de: {
    feb25: "2. Februar 2025",
    aug25: "2. August 2025",
    jul26: "27. Juli 2026",
    aug26: "2. August 2026",
    dec26: "2. Dezember 2026",
    dec27: "2. Dezember 2027",
    aug28: "2. August 2028",
  },
};

/**
 * From when an article applies. Written out from Article 113 of the amended Act; the test
 * checks that the dates used here are the ones in that article. Annexes and recitals have none.
 */
export function appliesFrom(
  article: { id: string; chapter: string; section: string },
  lang: Lang,
): string | undefined {
  if (!article.id.startsWith("art-") || article.id === "art-113") return undefined;
  const d = DATES[lang];
  const number = Number.parseInt(article.id.slice(4), 10);
  const chapter = /^\S+ ([IVX]+)/.exec(article.chapter)?.[1];
  const section = /\d/.exec(article.section.split(":")[0] ?? "")?.[0];
  const from = (date: string) => (lang === "en" ? `Applies from ${date}` : `Gilt ab ${date}`);
  if (article.id === "art-5") {
    return lang === "en"
      ? `${from(d.feb25)}. Paragraph 1, points (ba) and (bb), and paragraphs 1a and 1b: from ${d.dec26}`
      : `${from(d.feb25)}. Absatz 1 Buchstaben ba und bb sowie Absätze 1a und 1b: ab ${d.dec26}`;
  }
  if (number >= 102 && number <= 110) return from(d.jul26);
  if (chapter === "I" || chapter === "II") return from(d.feb25);
  if (chapter === "III" && section && "123".includes(section)) {
    const rest =
      article.id !== "art-6"
        ? ""
        : lang === "en"
          ? `. Paragraph 5: from ${d.aug26}`
          : `. Absatz 5: ab ${d.aug26}`;
    return (
      (lang === "en"
        ? `${from(d.dec27)} (high-risk under Annex III) or ${d.aug28} (under Annex I)`
        : `${from(d.dec27)} (hochriskant nach Anhang III) oder ${d.aug28} (nach Anhang I)`) + rest
    );
  }
  const early =
    (chapter === "III" && section === "4") ||
    ["V", "VII", "XII"].includes(chapter ?? "") ||
    article.id === "art-78";
  return from(early && article.id !== "art-101" ? d.aug25 : d.aug26);
}
