"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  ["/", "Search"],
  ["/en/art-1/", "Read"],
  ["/answers/", "Answers"],
  ["/evaluation/", "Evaluation"],
] as const;

export function Nav() {
  const path = usePathname();
  const isReader = /^\/(en|de)\//.test(path);
  const current = (href: string) => (href === "/en/art-1/" ? isReader : path === href);
  return (
    <nav aria-label="Main">
      {LINKS.map(([href, label]) => (
        <Link key={href} href={href} aria-current={current(href) ? "page" : undefined}>
          {label}
        </Link>
      ))}
    </nav>
  );
}
