import { readFileSync } from "node:fs";
import path from "node:path";
import { createCanvas, loadImage, type Canvas } from "@napi-rs/canvas";
import { renderToBuffer } from "@react-pdf/renderer";
import { createElement } from "react";
import type { Baski, Kaynak, Sayfa } from "../src/api/tipler";
import { kagidiHazirla, type HazirKagit } from "../src/kagit/hazirla";
import { KagitPdf, yaziTipleriniKaydet } from "../src/kagit/KagitPdf";
import { yaziTipiAc } from "../src/kagit/olcum";
import { YAZI_TIPLERI, yaziTipiSec, type KagitYaziTipi } from "../src/kagit/yaziTipi";
import type { SayfaGoruntusu, TuvalAc } from "../src/kagit/kirp";
import { kokKlasor } from "./kok";

const kok = kokKlasor;
const acik = (ad: KagitYaziTipi, agirlik: "yol" | "kalin" = "yol") => yaziTipiAc(readFileSync(path.join(kok, "public", YAZI_TIPLERI[ad][agirlik])));
export const fontlar = { arial: acik("arial"), verdana: acik("verdana"), opendyslexic: acik("opendyslexic") };
export const kalinFontlar = { arial: acik("arial", "kalin"), verdana: acik("verdana", "kalin"), opendyslexic: acik("opendyslexic", "kalin") };
export const font = fontlar.arial;
export const tuvalAc = createCanvas as unknown as TuvalAc;
yaziTipleriniKaydet(path.join(kok, "public"));

export const sahteSayfaDosyasi = (kagitId: string, no: number) => path.join(kok, `public/sahte/${kagitId}-${no}.png`);

export async function goruntuleriAc(kagitId: string, sayfalar: Sayfa[]): Promise<Map<number, SayfaGoruntusu>> {
  return new Map(
    await Promise.all(sayfalar.map(async (s) => [s.no, await loadImage(sahteSayfaDosyasi(kagitId, s.no))] as const)),
  );
}

export async function hazirla(baski: Baski, sayfalar: Sayfa[], kaynak: Kaynak = "pdf"): Promise<HazirKagit> {
  return kagidiHazirla({ baski, kaynak, sayfalar, goruntuler: await goruntuleriAc(baski.kagit.id, sayfalar), font: fontlar[yaziTipiSec(baski.ayarlar)], kalin: kalinFontlar[yaziTipiSec(baski.ayarlar)], tuvalAc });
}

export const pdfUret = (...kagitlar: HazirKagit[]): Promise<Buffer> =>
  renderToBuffer(createElement(KagitPdf, { kagitlar }) as Parameters<typeof renderToBuffer>[0]);

export async function pdfAc(pdf: Uint8Array) {
  const { getDocument } = await import("pdfjs-dist/legacy/build/pdf.mjs");
  return getDocument({ data: new Uint8Array(pdf), verbosity: 0 }).promise;
}
type Belge = Awaited<ReturnType<typeof pdfAc>>;

/** PDF sayfasını resme çevirir. */
export async function sayfayiCiz(belge: Belge, no: number, dpi: number): Promise<Canvas> {
  const sayfa = await belge.getPage(no);
  const viewport = sayfa.getViewport({ scale: dpi / 72 });
  const tuval = createCanvas(Math.round(viewport.width), Math.round(viewport.height));
  await sayfa.render({ canvas: tuval as never, viewport }).promise;
  return tuval;
}

export async function metinler(belge: Belge, no: number): Promise<string[]> {
  const icerik = await (await belge.getPage(no)).getTextContent();
  return icerik.items.flatMap((i) => ("str" in i && i.str.trim() ? [i.str] : []));
}
