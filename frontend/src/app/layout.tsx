import type { Metadata } from "next";
import { Doto, IBM_Plex_Mono, Source_Serif_4 } from "next/font/google";
import Link from "next/link";

import { AccessGate } from "@/components/access-gate";
import { SHOWCASE } from "@/lib/showcase";

import "./globals.css";

// Three voices: a text serif for everything read, a mono for everything measured or clicked,
// and a dot-matrix face for the masthead only.
const serif = Source_Serif_4({ variable: "--font-text-serif", subsets: ["latin"], axes: ["opsz"], style: ["normal", "italic"] });
const mono = IBM_Plex_Mono({ variable: "--font-plex-mono", subsets: ["latin"], weight: ["400", "500"] });
const masthead = Doto({ variable: "--font-doto-mark", subsets: ["latin"], axes: ["ROND"], weight: "variable" });

export const metadata: Metadata = {
  title: "Groupchat Gazette",
  description:
    "Upload a WhatsApp export. Discover the personalities behind the messages — then see your group as an anime, sitcom, fantasy kingdom or superhero universe.",
  robots: { index: false },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${serif.variable} ${mono.variable} ${masthead.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:bg-ink focus:px-3 focus:py-2 focus:text-paper"
        >
          Skip to content
        </a>
        <header className="border-b border-line">
          <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-5">
            <Link href="/" className="flex items-baseline gap-2" aria-label="Groupchat Gazette — home">
              <span className="masthead text-[27px] leading-none">Groupchat Gazette</span>
            </Link>
            <nav className="flex items-center gap-5 font-mono text-[13px] text-ink-2">
              <Link href="/" className="hover:text-ink">
                {SHOWCASE ? "Home" : "My chats"}
              </Link>
              {!SHOWCASE && (
                <Link href="/recover" className="hidden hover:text-ink sm:inline">
                  Recover
                </Link>
              )}
              <Link href="/privacy" className="hover:text-ink">
                Privacy
              </Link>
            </nav>
          </div>
        </header>
        <main id="main" className="flex-1">
          {children}
        </main>
        <footer className="border-t border-line py-6 font-mono text-[11px] leading-relaxed text-muted">
          <div className="mx-auto flex max-w-6xl flex-wrap justify-between gap-3 px-5">
            <span>Entertainment, not psychology. Reports describe chat behaviour only — never a whole person.</span>
            {!SHOWCASE && <span>
              Your chats are encrypted at rest and deleted automatically.{" "}
              <Link href="/recover" className="underline underline-offset-4 hover:text-ink">
                Recover a chat
              </Link>
            </span>}
          </div>
        </footer>
        <AccessGate />
      </body>
    </html>
  );
}
