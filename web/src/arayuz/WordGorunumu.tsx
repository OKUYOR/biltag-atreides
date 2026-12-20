"use client";

import { useState, type SyntheticEvent } from "react";
import { Hata, Yukleniyor } from "./parcalar";

/**
 * Çerçevenin içinde betik çalışmaz, hiçbir adrese istek gidemez: yalnızca belgenin kendi içindeki
 * biçim, resim ve yazı tipleri yüklenir. Belge tarayıcıdan dışarı çıkmaz.
 */
const BOS_SAYFA = `<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:">`;

const DUZEN = "body{margin:0}.docx-wrapper{background:#fff;padding:0;display:block}.docx-wrapper>section.docx{padding:16px!important;margin:0;box-shadow:none}";

async function ciz(belge: Blob, cerceve: HTMLIFrameElement) {
  const sayfa = cerceve.contentDocument!;
  // Kitaplık yalnızca belge açılınca indirilir.
  const { renderAsync } = await import("docx-preview");
  // Kâğıt ölçüsü yerine panel genişliği kullanılır: yazı okunur boyda kalır.
  await renderAsync(belge, sayfa.body, sayfa.head, {
    useBase64URL: true,
    renderAltChunks: false,
    ignoreWidth: true,
    ignoreHeight: true,
  });
  sayfa.querySelectorAll("a[href]").forEach((a) => a.removeAttribute("href"));
  sayfa.head.insertAdjacentHTML("beforeend", `<style>${DUZEN}</style>`);
  // Sabit genişlikli bir tablo yine de taşıyorsa tümü küçültülür; yana kaydırmak gerekmez.
  const oran = cerceve.clientWidth / sayfa.documentElement.scrollWidth;
  if (oran > 0 && oran < 1) sayfa.body.style.setProperty("zoom", String(oran));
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
