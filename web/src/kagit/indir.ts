// Yalnızca tarayıcıda çalışır: verileri istemciden alır, kâğıtları hazırlar ve PDF'i kurar.
import { pdf } from "@react-pdf/renderer";
import type { Font } from "fontkit";
import { createElement } from "react";
import type { Api } from "../api/istemci";
import type { Kaynak, Sayfa } from "../api/tipler";
import { kagidiHazirla, type HazirKagit } from "./hazirla";
import { KagitPdf, yaziTipleriniKaydet } from "./KagitPdf";
import type { TuvalAc } from "./kirp";
import { yaziTipiAc } from "./olcum";
import { YAZI_TIPLERI, yaziTipiSec, type KagitYaziTipi } from "./yaziTipi";

const tuvalAc: TuvalAc = (genislik, yukseklik) => {
  const tuval = document.createElement("canvas");
  tuval.width = genislik;
  tuval.height = yukseklik;
  return tuval as ReturnType<TuvalAc>;
};

async function yaziTipiYukle(ad: KagitYaziTipi, agirlik: "yol" | "kalin" = "yol"): Promise<Font> {
  const yanit = await fetch(YAZI_TIPLERI[ad][agirlik]);
  if (!yanit.ok) throw new Error("Yazı tipi yüklenemedi. Sayfayı yenileyip yeniden deneyin.");
  return yaziTipiAc(await yanit.arrayBuffer());
}

/** Önizleme ve PDF aynı hazır kâğıttan çizilir; ekranda görülen, basılandır. */
export async function kagitlariHazirla(
  api: Api, { kaynak, sayfalar, idler }: { kaynak: Kaynak; sayfalar: Sayfa[]; idler: string[] },
): Promise<(HazirKagit & { id: string })[]> {
  const baskilar = await Promise.all(idler.map((id) => api.baski(id)));
  const adlar = [...new Set(baskilar.map((b) => yaziTipiSec(b.ayarlar)))];
  const kalinAdlar = [...new Set(baskilar.filter((b) => b.ayarlar.kalin_sayilar).map((b) => yaziTipiSec(b.ayarlar)))];
  const [fontlar, kalinlar, goruntuler] = await Promise.all([
    Promise.all(adlar.map(async (ad) => [ad, await yaziTipiYukle(ad)] as const)),
    Promise.all(kalinAdlar.map(async (ad) => [ad, await yaziTipiYukle(ad, "kalin")] as const)),
    Promise.all(sayfalar.map(async (s) => [s.no, await createImageBitmap(await api.sayfaGorseli(s.gorsel))] as const)),
  ]);
  try {
    return baskilar.map((baski, i) => ({
      id: idler[i]!,
      ...kagidiHazirla({
        baski, kaynak, sayfalar, goruntuler: new Map(goruntuler), font: new Map(fontlar).get(yaziTipiSec(baski.ayarlar))!, kalin: new Map(kalinlar).get(yaziTipiSec(baski.ayarlar)), tuvalAc,
      }),
    }));
  } finally {
    goruntuler.forEach(([, g]) => g.close());
  }
}

export async function pdfYap(kagitlar: HazirKagit[]): Promise<{ blob: Blob; ad: string }> {
  yaziTipleriniKaydet();
  const belge = createElement(KagitPdf, { kagitlar }) as Parameters<typeof pdf>[0];
  // Dosya adında öğrenci adı bulunmaz.
  return { blob: await pdf(belge).toBlob(), ad: `kagit-${kagitlar.map((k) => k.isaret_no).join("-")}.pdf` };
}
