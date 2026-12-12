import type { Metadata } from "next";
import { Geist, Geist_Mono, Instrument_Serif } from "next/font/google";
import Link from "next/link";

import { AccessGate } from "@/components/access-gate";

import "./globals.css";

const sans = Geist({ variable: "--font-geist", subsets: ["latin"] });
const mono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });
const display = Instrument_Serif({ variable: "--font-serif-display", subsets: ["latin"], weight: "400" });

export const metadata: Metadata = {
  title: "Groupchat Gazette",
  description:
    "Upload a WhatsApp export. Discover the personalities behind the messages — then see your group as an anime, sitcom, fantasy kingdom or superhero universe.",
  robots: { index: false },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable} ${display.variable} h-full antialiased`}>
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
              <span className="font-display text-2xl leading-none">Groupchat Gazette</span>
            </Link>
            <nav className="flex items-center gap-5 text-sm text-ink-2">
              <Link href="/" className="hover:text-ink">
                My chats
              </Link>
              <Link href="/privacy" className="hover:text-ink">
                Privacy
              </Link>
            </nav>
          </div>
        </header>
        <main id="main" className="flex-1">
          {children}
        </main>
        <footer className="border-t border-line py-6 text-xs text-muted">
          <div className="mx-auto flex max-w-6xl flex-wrap justify-between gap-3 px-5">
            <span>Entertainment, not psychology. Reports describe chat behaviour only — never a whole person.</span>
            <span>Your chats are encrypted at rest and deleted automatically.</span>
          </div>
        </footer>
        <AccessGate />
      </body>
    </html>
  );
}
