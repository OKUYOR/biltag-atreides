"use client";

import { useState } from "react";
import { apiAl } from "@/api/istemci";
import { Dugme, hataMetni } from "./parcalar";

export function PdfDugmesi({ kagitId, uyarlanmisKagitId, sayfaVar }: {
  kagitId: string;
  uyarlanmisKagitId: string;
  sayfaVar: boolean;
}) {
  const [hazirlaniyor, setHazirlaniyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  if (!sayfaVar)
    return <p className="text-base">Özgün sayfalar yok (Word dosyası veya süresi dolmuş kâğıt), PDF üretilemez.</p>;

  const indir = async () => {
    setHata(null);
    setHazirlaniyor(true);
    try {
      // react-pdf yalnızca gerektiğinde ve yalnızca tarayıcıda yüklenir.
      const { kagitPdfUret, dosyaIndir } = await import("@/kagit/indir");
      const { blob, ad } = await kagitPdfUret(await apiAl(), kagitId, uyarlanmisKagitId);
      dosyaIndir(blob, ad);
    } catch (h) {
      setHata(hataMetni(h));
    } finally {
      setHazirlaniyor(false);
    }
  };
  return (
    <div>
      <Dugme onClick={() => void indir()} disabled={hazirlaniyor}>{hazirlaniyor ? "Hazırlanıyor…" : "PDF indir"}</Dugme>
      {hata && <p role="alert" className="mt-2 text-kirmizi"><strong>Hata:</strong> {hata}</p>}
    </div>
  );
}
