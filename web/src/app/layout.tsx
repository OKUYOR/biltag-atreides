import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import { Cerceve } from "@/arayuz/Cerceve";
import { Miknatis } from "@/arayuz/Miknatis";
import { ILK_GORUNUM } from "@/arayuz/ilkGorunum";
import "./globals.css";

export const metadata: Metadata = {
  title: "BEP-Köprü",
  description: "Öğretmenin kendi kâğıdını koruyarak soru metinlerini uyarlar.",
};

export default function KokDuzen({ children }: { children: ReactNode }) {
  return (
    <html lang="tr" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: ILK_GORUNUM }} />
      </head>
      <body className="flex min-h-screen flex-col bg-zemin text-[15px] leading-normal text-murekkep antialiased">
        <Miknatis />
        <Cerceve>{children}</Cerceve>
      </body>
    </html>
  );
}
