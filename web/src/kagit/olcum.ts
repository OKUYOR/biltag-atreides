// Yeni soru metnini satırlara böler ve boyunu bulur. Satırları biz böldüğümüz ve
// PDF'e tek tek yazdığımız için ölçülen yükseklik ile basılan aynıdır.
import { create, type Font } from "fontkit";

export const PUNTO_MM = 25.4 / 72;
export const SATIR_ARALIGI = 1.5;

export interface Satir {
  metin: string;
  /** Parçanın sol kenarından uzaklık. */
  x_mm: number;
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

export const metinGenisligi = (font: Font, metin: string, punto: number) =>
  (font.layout(metin).advanceWidth / font.unitsPerEm) * punto * PUNTO_MM;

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
  { etiket, cumleler, punto, genislik_mm, satir_araligi = SATIR_ARALIGI }: { etiket: string; cumleler: string[]; punto: number; genislik_mm: number; satir_araligi?: number },
): OlculmusMetin {
  const girinti = etiket ? metinGenisligi(font, `${etiket} `, punto) : 0;
  const satirlar = cumleler
    .flatMap((c) => satirlaraBol(c, genislik_mm - girinti, (m) => metinGenisligi(font, m, punto)))
    .map((metin) => ({ metin, x_mm: girinti }));
  const satir_boyu_mm = punto * PUNTO_MM * satir_araligi;
  const em_mm = (punto * PUNTO_MM) / font.unitsPerEm;
  // Uzun harfli yazı tipinde (OpenDyslexic) son satırın kuyruğu satır boyunu aşar; payı eklenir.
  const tasma_mm = Math.max(0, (font.ascent - font.descent) * em_mm - satir_boyu_mm);
  return {
    punto, etiket, satirlar, satir_boyu_mm, taban_mm: font.ascent * em_mm,
    yukseklik_mm: satirlar.length * satir_boyu_mm + tasma_mm,
  };
}
