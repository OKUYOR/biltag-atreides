// Yalnızca tarayıcıda çalışır: verileri istemciden alır, PDF'i kurar ve indirir.
import { pdf } from "@react-pdf/renderer";
import { createElement } from "react";
import type { Api } from "../api/istemci";
import { kagidiHazirla } from "./hazirla";
import { KagitPdf, yaziTipiniKaydet } from "./KagitPdf";
import type { TuvalAc } from "./kirp";
import { yaziTipiAc } from "./olcum";

const YAZI_TIPI = "/yazi-tipi/LiberationSans-Regular.ttf";

const tuvalAc: TuvalAc = (genislik, yukseklik) => {
  const tuval = document.createElement("canvas");
  tuval.width = genislik;
  tuval.height = yukseklik;
  return tuval as ReturnType<TuvalAc>;
};

async function yaziTipiYukle() {
  const yanit = await fetch(YAZI_TIPI);
  if (!yanit.ok) throw new Error("Yazı tipi yüklenemedi. Sayfayı yenileyip yeniden deneyin.");
  return yaziTipiAc(await yanit.arrayBuffer());
}

export class SayfaYokHatasi extends Error {
  constructor() {
    super("Bu kâğıdın özgün sayfaları yok: Word dosyasından geldi veya özgün dosya silindi. PDF üretilemez.");
    this.name = "SayfaYokHatasi";
  }
}

export async function kagitPdfUret(api: Api, kagitId: string, uyarlanmisKagitId: string): Promise<{ blob: Blob; ad: string }> {
  const [{ kagit: ozgun, sayfalar }, baski] = await Promise.all([api.kagit(kagitId), api.baski(uyarlanmisKagitId)]);
  if (!sayfalar) throw new SayfaYokHatasi();

  const [font, goruntuler] = await Promise.all([
    yaziTipiYukle(),
    Promise.all(sayfalar.map(async (s) => [s.no, await createImageBitmap(await api.sayfaGorseli(s.gorsel))] as const)),
  ]);
  try {
    const kagit = kagidiHazirla({ baski, kaynak: ozgun.kaynak, sayfalar, goruntuler: new Map(goruntuler), font, tuvalAc });
    yaziTipiniKaydet(YAZI_TIPI);
    const belge = createElement(KagitPdf, { kagit }) as Parameters<typeof pdf>[0];
    // Dosya adında öğrenci adı bulunmaz.
    return { blob: await pdf(belge).toBlob(), ad: `kagit-${baski.isaret_no}.pdf` };
  } finally {
    goruntuler.forEach(([, g]) => g.close());
  }
}

export function dosyaIndir(blob: Blob, ad: string) {
  const adres = URL.createObjectURL(blob);
  const bag = document.createElement("a");
  bag.href = adres;
  bag.download = ad;
  bag.click();
  setTimeout(() => URL.revokeObjectURL(adres), 60_000);
}
