import "@fontsource-variable/public-sans";
import "@fontsource-variable/source-serif-4";
import "./globals.css";
import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { Nav } from "@/components/nav";

export const metadata: Metadata = {
  title: { default: "AI Act Reader", template: "%s | AI Act Reader" },
  description:
    "Search and read the EU AI Act in English and German, as amended in July 2026, and see answers checked against the text.",
};

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a className="skip" href="#main">
          Skip to content
        </a>
        <header className="top">
          <div>
            <Link href="/" className="brand">
              AI Act Reader
            </Link>
            <Nav />
          </div>
        </header>
        <main id="main" className="page">
          {children}
        </main>
        <footer className="foot">
          <div>
            <p>
              Not legal advice. This is an unofficial tool, not a service of the European Union.
              Only the Official Journal is authentic.
            </p>
            <p>
              Articles and annexes: consolidated text of 27 July 2026. Recitals: Official Journal,
              12 July 2024. © European Union, 1998-2026, source:{" "}
              <a href="https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:02024R1689-20260727">
                EUR-Lex
              </a>
              , reused under{" "}
              <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Changes: split
              into numbered parts, footnotes left out, links and change bars added.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
