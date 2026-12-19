import { readFileSync } from "node:fs";
import path from "node:path";
import { createCanvas, loadImage, type Canvas } from "@napi-rs/canvas";
import { renderToBuffer } from "@react-pdf/renderer";
import { createElement } from "react";
import type { Baski, Kaynak, Sayfa } from "../src/api/tipler";
import { kagidiHazirla, type HazirKagit } from "../src/kagit/hazirla";
import { KagitPdf, yaziTipiniKaydet } from "../src/kagit/KagitPdf";
import { yaziTipiAc } from "../src/kagit/olcum";
import type { SayfaGoruntusu, TuvalAc } from "../src/kagit/kirp";
import { kokKlasor } from "./kok";

const kok = kokKlasor;
const yaziTipiYolu = path.join(kok, "public/yazi-tipi/LiberationSans-Regular.ttf");
export const font = yaziTipiAc(readFileSync(yaziTipiYolu));
export const tuvalAc = createCanvas as unknown as TuvalAc;
yaziTipiniKaydet(yaziTipiYolu);

export const sahteSayfaDosyasi = (kagitId: string, no: number) => path.join(kok, `public/sahte/${kagitId}-${no}.png`);

export async function goruntuleriAc(kagitId: string, sayfalar: Sayfa[]): Promise<Map<number, SayfaGoruntusu>> {
  return new Map(
    await Promise.all(sayfalar.map(async (s) => [s.no, await loadImage(sahteSayfaDosyasi(kagitId, s.no))] as const)),
  );
}

export async function hazirla(baski: Baski, sayfalar: Sayfa[], kaynak: Kaynak = "pdf"): Promise<HazirKagit> {
  return kagidiHazirla({ baski, kaynak, sayfalar, goruntuler: await goruntuleriAc(baski.kagit.id, sayfalar), font, tuvalAc });
}

export const pdfUret = (kagit: HazirKagit): Promise<Buffer> =>
  renderToBuffer(createElement(KagitPdf, { kagit }) as Parameters<typeof renderToBuffer>[0]);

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
