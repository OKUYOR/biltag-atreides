import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "BEP-Köprü",
  description: "Öğretmenin kendi kâğıdını koruyarak soru metinlerini uyarlar.",
};

export default function KokDuzen({ children }: { children: ReactNode }) {
  return (
    <html lang="tr">
      <body className="min-h-screen bg-white text-lg text-neutral-900 antialiased">{children}</body>
    </html>
  );
}
