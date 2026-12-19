import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import "@fontsource/andika/400.css";
import "@fontsource/andika/700.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "BEP-Köprü",
  description: "Öğretmenin kendi kâğıdını koruyarak soru metinlerini uyarlar.",
};

export default function KokDuzen({ children }: { children: ReactNode }) {
  return (
    <html lang="tr">
      <body className="min-h-screen bg-white text-lg text-murekkep antialiased">
        <header className="bg-murekkep text-white">
          <div className="mx-auto max-w-7xl px-4 py-3">
            <Link href="/" className="text-xl font-bold focus-visible:outline-fosfor">BEP-Köprü</Link>
          </div>
        </header>
        {children}
      </body>
    </html>
  );
}
