"use client";

import { useState, type SyntheticEvent } from "react";
import { Hata, Yukleniyor } from "./parcalar";

/**
 * Çerçevenin içinde betik çalışmaz, hiçbir adrese istek gidemez: yalnızca belgenin kendi içindeki
 * biçim, resim ve yazı tipleri yüklenir. Belge tarayıcıdan dışarı çıkmaz.
 */
const BOS_SAYFA = `<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:">`;

async function ciz(belge: Blob, cerceve: HTMLIFrameElement) {
  const sayfa = cerceve.contentDocument!;
  // Kitaplık yalnızca belge açılınca indirilir.
  const { renderAsync } = await import("docx-preview");
  await renderAsync(belge, sayfa.body, sayfa.head, {
    useBase64URL: true,
    renderAltChunks: false,
  });
  sayfa.querySelectorAll("a[href]").forEach((a) => a.removeAttribute("href"));
  // Sayfa panelden genişse küçültülür; yana kaydırmak gerekmez.
  const genislik = sayfa.querySelector<HTMLElement>("section.docx")?.offsetWidth ?? 0;
  const oran = cerceve.clientWidth / (genislik + 40);
  if (genislik > 0 && oran > 0 && oran < 1) sayfa.body.style.setProperty("zoom", String(oran));
}

/** Word (.docx) belgesini yalnızca göstermek için tarayıcıda çizer. */
export function WordGorunumu({ belge, baslik, className }: { belge: Blob; baslik: string; className: string }) {
  const [durum, setDurum] = useState<"hazirlaniyor" | "hazir" | "hata">("hazirlaniyor");
  const yuklendi = (olay: SyntheticEvent<HTMLIFrameElement>) => {
    void ciz(belge, olay.currentTarget).then(
      () => setDurum("hazir"),
      () => setDurum("hata"),
    );
  };
  return (
    <>
      {durum === "hazirlaniyor" && <Yukleniyor>Belge hazırlanıyor…</Yukleniyor>}
      {durum === "hata" && <Hata mesaj="Belge görüntülenemedi. İndirerek açabilirsiniz." />}
      <iframe sandbox="allow-same-origin" srcDoc={BOS_SAYFA} onLoad={yuklendi} title={baslik} className={className} />
    </>
  );
}
