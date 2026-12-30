import Link from "next/link";
import type { Group } from "@/lib/law";
import type { Lang } from "@/lib/search";

type Props = { groups: Group[]; lang: Lang; current?: string };

/**
 * On an article page only the current chapter is listed and the others are links. The full
 * list on each of the 626 pages would make the site several times larger.
 */
export function Toc({ groups, lang, current }: Props) {
  const isOpen = (group: Group) => group.items.some((x) => x.id === current);
  return (
    <div className="toc" lang={lang}>
      {groups.map((group) =>
        current && !isOpen(group) ? (
          <Link
            key={group.key}
            className="group"
            href={`/${lang}/${group.items[0]?.id}/`}
            prefetch={false}
          >
            {group.label}
          </Link>
        ) : (
        <details key={group.key} open={isOpen(group)}>
          <summary>{group.label}</summary>
          <ul className={group.key === "recital" ? "recitals" : undefined}>
            {group.items.map((x) => (
              <li key={x.id}>
                <Link
                  href={`/${lang}/${x.id}/`}
                  prefetch={false}
                  aria-current={x.id === current ? "page" : undefined}
                >
                  {group.key === "recital" ? (
                    <span aria-label={x.name}>{x.id.slice(4)}</span>
                  ) : (
                    <>
                      <span className="n">{x.name}</span> {x.title}
                    </>
                  )}
                </Link>
              </li>
            ))}
          </ul>
        </details>
        ),
      )}
    </div>
  );
}
