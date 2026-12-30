"use client";

import {
  BookOpen,
  Code,
  Info,
  LayoutGrid,
  Lightbulb,
  Menu,
  Monitor,
  Moon,
  PanelLeft,
  ShieldCheck,
  SquarePen,
  Sun,
  Trash2,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { type ReactNode, Suspense, useEffect, useRef, useState } from "react";
import { threadStore, titleOfThread, useThreads } from "@/lib/ask/threads";
import { useAsk } from "@/lib/ask/use-ask";

const OTHERS = [
  ["brandcheck", "https://brandcheck.amplify.app"],
  ["german-chat-judge", "https://german-chat-judge.amplify.app"],
  ["belegt", "https://belegt.amplify.app"],
  ["attribution-lab", "https://attribution-lab.amplify.app"],
  ["llm-cost-gateway", "https://llm-cost-gateway.amplify.app"],
];

const Mark = () => (
  <span className="mark" aria-hidden="true">
    §
  </span>
);

/** The frame around every page: sidebar on wide screens, top bar with a drawer on phones. */
export function Shell({ children }: { children: ReactNode }) {
  const [drawer, setDrawer] = useState(false);
  const opener = useRef<HTMLButtonElement>(null);
  const side = useRef<HTMLElement>(null);
  const path = usePathname();
  const router = useRouter();

  useEffect(() => setDrawer(false), [path]);
  useEffect(() => {
    if (drawer) side.current?.querySelector<HTMLElement>("a, button")?.focus();
  }, [drawer]);
  useEffect(() => {
    const press = (event: KeyboardEvent) => {
      if (event.key === "Escape") setDrawer(false);
      if (event.key.toLowerCase() !== "k" || !(event.metaKey || event.ctrlKey)) return;
      event.preventDefault();
      // The search in the reader, the question field everywhere else.
      const fields = [...document.querySelectorAll<HTMLElement>("[data-shortcut]")];
      const field = fields.find((x) => x.offsetParent !== null);
      if (field) field.focus();
      else router.push("/");
    };
    window.addEventListener("keydown", press);
    return () => window.removeEventListener("keydown", press);
  }, [router]);

  const toggle = () => {
    const root = document.documentElement;
    const open = side.current ? side.current.offsetWidth > 100 : true;
    root.dataset.sidebar = open ? "closed" : "open";
    try {
      localStorage.setItem("aiact:sidebar", root.dataset.sidebar);
    } catch {
      // Only the preference is lost.
    }
  };
  const close = () => {
    setDrawer(false);
    opener.current?.focus();
  };

  return (
    <div className="app">
      <header className="topbar">
        <button
          ref={opener}
          type="button"
          className="icon"
          aria-label="Open menu"
          aria-expanded={drawer}
          onClick={() => setDrawer(true)}
        >
          <Menu />
        </button>
        <Link href="/" className="brand">
          <Mark /> AI Act Reader
        </Link>
        <Link href="/" className="icon" aria-label="New question">
          <SquarePen />
        </Link>
      </header>
      {drawer && <div className="scrim" onClick={close} />}
      <aside ref={side} className={drawer ? "side out" : "side"} aria-label="Menu">
        <div className="side-top">
          <Link href="/" className="brand">
            <Mark /> <span>AI Act Reader</span>
          </Link>
          <button type="button" className="icon fold" aria-label="Open or close the sidebar" title="Open or close the sidebar" onClick={toggle}>
            <PanelLeft />
          </button>
          <button type="button" className="icon shut" aria-label="Close menu" onClick={close}>
            <X />
          </button>
        </div>
        <nav aria-label="Main">
          <Item href="/" icon={<SquarePen />} onPick={() => setDrawer(false)}>
            New question
          </Item>
          <Item href="/en/" icon={<BookOpen />} on={/^\/(en|de)\//.test(path)}>
            Browse the Act
          </Item>
          <Item href="/examples/" icon={<Lightbulb />} on={path.startsWith("/examples")}>
            Examples
          </Item>
        </nav>
        <Suspense>
          <Recent onPick={() => setDrawer(false)} />
        </Suspense>
        <div className="side-end">
          <Item href="/how-it-works/" icon={<Info />} on={/^\/(how-it-works|answers)/.test(path)}>
            How it works
          </Item>
          <Item href="/privacy/" icon={<ShieldCheck />} on={path.startsWith("/privacy")}>
            Privacy
          </Item>
          <a className="item" href="https://github.com/jayAInth/ai-act-reader" title="Source code">
            <Code /> <span>Source code</span>
          </a>
          <details className="others">
            <summary className="item" title="Other apps">
              <LayoutGrid /> <span>Other apps</span>
            </summary>
            <ul>
              {OTHERS.map(([name, href]) => (
                <li key={name}>
                  <a href={href}>{name}</a>
                </li>
              ))}
            </ul>
          </details>
          <div className="base">
            <p>Built by Jayanth Balaji Uppu</p>
            <Theme />
          </div>
        </div>
      </aside>
      {children}
    </div>
  );
}

type ItemProps = { href: string; icon: ReactNode; children: string; on?: boolean; onPick?: () => void };
const Item = ({ href, icon, children, on, onPick }: ItemProps) => (
  <Link className="item" href={href} title={children} aria-current={on ? "page" : undefined} onClick={onPick}>
    {icon} <span>{children}</span>
  </Link>
);

function Recent({ onPick }: { onPick: () => void }) {
  const threads = useThreads();
  const { running, stop } = useAsk();
  const router = useRouter();
  const path = usePathname();
  const current = useSearchParams().get("t");
  const [sure, setSure] = useState(false);
  const remove = (id: string) => {
    if (running === id) stop();
    threadStore.remove(id);
    if (current === id) router.push("/");
  };
  const clear = () => {
    if (!sure) {
      setSure(true);
      return;
    }
    stop();
    threadStore.clear();
    setSure(false);
    if (current) router.push("/");
  };
  return (
    <section className="recent" aria-label="Recent questions">
      <div className="recent-head">
        <h2>Recent</h2>
        {threads.length > 0 && (
          <button type="button" className="quiet" onClick={clear} onBlur={() => setSure(false)}>
            {sure ? "Delete all?" : "Clear all"}
          </button>
        )}
      </div>
      {threads.length === 0 && <p>Your questions appear here. They stay in this browser.</p>}
      <ul>
        {threads.map((t) => (
          <li key={t.id}>
            <Link
              href={`/?t=${t.id}`}
              prefetch={false}
              title={titleOfThread(t)}
              aria-current={path === "/" && current === t.id ? "page" : undefined}
              onClick={onPick}
            >
              {running === t.id && <span className="spinner" aria-label="Being answered" role="img" />}
              <span>{titleOfThread(t)}</span>
            </Link>
            <button type="button" className="icon" aria-label={`Delete: ${titleOfThread(t)}`} onClick={() => remove(t.id)}>
              <Trash2 />
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

const THEMES = [
  ["system", "Follow the system", Monitor],
  ["light", "Light", Sun],
  ["dark", "Dark", Moon],
] as const;

function Theme() {
  const [theme, setTheme] = useState<string>("system");
  useEffect(() => setTheme(document.documentElement.dataset.theme ?? "system"), []);
  const pick = (name: string) => {
    setTheme(name);
    if (name === "system") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = name;
    try {
      localStorage.setItem("aiact:theme", name);
    } catch {
      // Only the preference is lost.
    }
  };
  return (
    <div className="segments" role="group" aria-label="Theme">
      {THEMES.map(([name, label, Icon]) => (
        <button key={name} type="button" aria-label={label} title={label} aria-pressed={theme === name} onClick={() => pick(name)}>
          <Icon />
        </button>
      ))}
    </div>
  );
}
