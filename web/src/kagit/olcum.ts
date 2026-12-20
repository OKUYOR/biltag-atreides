// Yeni soru metnini satırlara böler ve boyunu bulur. Satırları biz böldüğümüz ve
// PDF'e tek tek yazdığımız için ölçülen yükseklik ile basılan aynıdır.
import { create, type Font } from "fontkit";
import { sayiParcalari } from "./hece";

export const PUNTO_MM = 25.4 / 72;
export const SATIR_ARALIGI = 1.5;
/** Harf ve kelime aralığı açıkken eklenen boşluk, puntoya oranla. */
export const HARF_EM = 0.12;
export const KELIME_EM = 0.3;
/** Cümle boşluğu açıkken cümleler arasına satır boyunun bu kadarı eklenir. */
export const CUMLE_BOSLUGU = 0.5;

export interface Satir {
  metin: string;
  /** Parçanın sol kenarından uzaklık. */
  x_mm: number;
  /** Parçanın üstünden uzaklık. */
  y_mm: number;
}
export interface OlculmusMetin {
  punto: number;
  /** Soru numarası; ilk satırın başına yazılır. */
  etiket: string;
  satirlar: Satir[];
  satir_boyu_mm: number;
  /** Satırın üstünden taban çizgisine uzaklık; react-pdf de metni buraya yazar. */
  taban_mm: number;
  yukseklik_mm: number;
}

export function yaziTipiAc(bayt: ArrayBuffer | Uint8Array): Font {
  const font = create(bayt instanceof Uint8Array ? bayt : new Uint8Array(bayt));
  if (!("layout" in font)) throw new Error("Yazı tipi dosyası tek bir yazı tipi içermeli.");
  return font;
}

export interface Bicim {
  harf_araligi?: boolean;
  /** Verilirse sayılar bu yazı tipiyle ölçülür (kalın sayılar). */
  kalin?: Font;
}

export function metinGenisligi(font: Font, metin: string, punto: number, { harf_araligi, kalin }: Bicim = {}) {
  const em = (f: Font, m: string) => f.layout(m).advanceWidth / f.unitsPerEm;
  const yazi = kalin ? sayiParcalari(metin).reduce((t, p) => t + em(p.sayi ? kalin : font, p.metin), 0) : em(font, metin);
  const ek = harf_araligi ? [...metin].length * HARF_EM + (metin.split(" ").length - 1) * KELIME_EM : 0;
  return (yazi + ek) * punto * PUNTO_MM;
}

/** Boşluklardan böler; tek başına sığmayan kelime harflerinden bölünür, kırpılmaz. */
function satirlaraBol(metin: string, genislik: number, olc: (m: string) => number): string[] {
  const satirlar: string[] = [];
  let satir = "";
  for (let kelime of metin.split(/\s+/).filter(Boolean)) {
    const aday = satir ? `${satir} ${kelime}` : kelime;
    if (olc(aday) <= genislik) {
      satir = aday;
      continue;
    }
    if (satir) satirlar.push(satir);
    while (olc(kelime) > genislik) {
      const harfler = [...kelime];
      let n = harfler.length - 1;
      while (n > 1 && olc(harfler.slice(0, n).join("")) > genislik) n--;
      if (n < 1) break;
      satirlar.push(harfler.slice(0, n).join(""));
      kelime = harfler.slice(n).join("");
    }
    satir = kelime;
  }
  if (satir) satirlar.push(satir);
  return satirlar;
}

/** Her cümle yeni satırda başlar; metin, soru numarasının sağından hizalanır. */
export function metniOlc(
  font: Font,
  { etiket, cumleler, punto, genislik_mm, satir_araligi = SATIR_ARALIGI, cumle_boslugu, ...bicim }:
    { etiket: string; cumleler: string[]; punto: number; genislik_mm: number; satir_araligi?: number; cumle_boslugu?: boolean } & Bicim,
): OlculmusMetin {
  // Numara kalın yazılmaz.
  const girinti = etiket ? metinGenisligi(font, `${etiket} `, punto, { harf_araligi: bicim.harf_araligi }) : 0;
  const satir_boyu_mm = punto * PUNTO_MM * satir_araligi;
  const satirlar = cumleler
    .flatMap((c, cumle) => satirlaraBol(c, genislik_mm - girinti, (m) => metinGenisligi(font, m, punto, bicim)).map((metin) => ({ metin, cumle })))
    .map(({ metin, cumle }, no) => ({ metin, x_mm: girinti, y_mm: no * satir_boyu_mm + (cumle_boslugu ? cumle * CUMLE_BOSLUGU * satir_boyu_mm : 0) }));
  const em_mm = (punto * PUNTO_MM) / font.unitsPerEm;
  // Uzun harfli yazı tipinde (OpenDyslexic) son satırın kuyruğu satır boyunu aşar; payı eklenir.
  const tasma_mm = Math.max(0, (font.ascent - font.descent) * em_mm - satir_boyu_mm);
  return {
    punto, etiket, satirlar, satir_boyu_mm, taban_mm: font.ascent * em_mm,
    yukseklik_mm: (satirlar.length ? satirlar.at(-1)!.y_mm + satir_boyu_mm : 0) + tasma_mm,
  };
}
