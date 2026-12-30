import "@fontsource-variable/inter";
import "@fontsource-variable/source-serif-4";
import "./globals.css";
import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Shell } from "@/components/sidebar";
import { AskProvider } from "@/lib/ask/use-ask";

const site = process.env.SITE_URL || "https://ai-act-reader-8ij0ig.amplify.app";

export const metadata: Metadata = {
  metadataBase: new URL(site),
  title: { default: "AI Act Reader: ask the EU AI Act", template: "%s | AI Act Reader" },
  description:
    "Ask the EU AI Act a question in English or German and see the passage behind every statement. Free, no account.",
  openGraph: { siteName: "AI Act Reader", type: "website" },
  twitter: { card: "summary_large_image" },
};
export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#ffffff" },
    { media: "(prefers-color-scheme: dark)", color: "#17181b" },
  ],
};

// Runs before the first paint, so that a saved theme or sidebar does not flash.
const EARLY = `try{var d=document.documentElement.dataset,s=localStorage,t=s.getItem("aiact:theme"),b=s.getItem("aiact:sidebar");if(t==="light"||t==="dark")d.theme=t;if(b)d.sidebar=b;if(location.pathname==="/"&&/[?&]t=/.test(location.search))d.thread="1"}catch(e){}`;

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        {/* A fixed text of our own, no visitor input. */}
        <script dangerouslySetInnerHTML={{ __html: EARLY }} />
      </head>
      <body>
        <a className="skip" href="#main">
          Skip to content
        </a>
        <AskProvider>
          <Shell>{children}</Shell>
        </AskProvider>
      </body>
    </html>
  );
}
