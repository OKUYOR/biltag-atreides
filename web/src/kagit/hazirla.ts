// Baskı verisi + özgün sayfalar → çizilmeye hazır kâğıt. Kendisi veri çekmez.
import type { Font } from "fontkit";
import type { Baski, Kaynak, Sayfa } from "../api/tipler";
import { kirp, type SayfaGoruntusu, type TuvalAc } from "./kirp";
import { metniOlc, type OlculmusMetin } from "./olcum";
import { yaziTipiSec, type KagitYaziTipi } from "./yaziTipi";
import { isaretYeri, yerlestir } from "./yerlesim";

interface Kutu {
  x_mm: number;
  y_mm: number;
  genislik_mm: number;
  yukseklik_mm: number;
}
export type CizimOgesi = Kutu & ({ tur: "goruntu"; src: string } | { tur: "metin"; metin: OlculmusMetin });
export interface HazirSayfa {
  genislik_mm: number;
  yukseklik_mm: number;
  ogeler: CizimOgesi[];
  isaret: { x_mm: number; y_mm: number };
}
export interface HazirKagit {
  isaret_no: number;
  yazi_tipi: KagitYaziTipi;
  renkli_hece: boolean;
  harf_araligi: boolean;
  kalin_sayilar: boolean;
  sayfalar: HazirSayfa[];
}

export function kagidiHazirla(girdi: {
  baski: Baski;
  kaynak: Kaynak;
  sayfalar: Sayfa[];
  goruntuler: Map<number, SayfaGoruntusu>;
  /** Öğrencinin ayarındaki yazı tipi (`yaziTipiSec`). */
  font: Font;
  /** Aynı yazı tipinin kalını; yalnızca "kalın sayılar" açıkken kullanılır. */
  kalin?: Font;
  tuvalAc: TuvalAc;
}): HazirKagit {
  const { baski, kaynak, sayfalar, goruntuler, font, kalin, tuvalAc } = girdi;
  const sorular = new Map(baski.sorular.map((s) => [s.soru_id, s]));

  // Değişen soruların metni, her parçanın kendi genişliğine göre ölçülür. Soru birden
  // çok parçaya bölünmüşse metnin tamamı ilkine yazılır, diğerlerinin yeri boş kalır.
  const metinler = new Map<object, OlculmusMetin | null>();
  const yazilan = new Set<string>();
  for (const sayfa of sayfalar) {
    for (const parca of sayfa.parcalar) {
      if (parca.tur !== "soru") continue;
      const soru = sorular.get(parca.soru_id);
      if (!soru?.degisti || !soru.cumleler) continue;
      metinler.set(
        parca,
        yazilan.has(parca.soru_id)
          ? null
          : metniOlc(font, {
              etiket: soru.etiket,
              cumleler: soru.cumleler,
              punto: Math.max(baski.ayarlar.punto, parca.ozgun_punto),
              satir_araligi: baski.ayarlar.satir_araligi,
              harf_araligi: baski.ayarlar.harf_araligi,
              cumle_boslugu: baski.ayarlar.cumle_boslugu,
              kalin: baski.ayarlar.kalin_sayilar ? kalin : undefined,
              genislik_mm: parca.genislik_mm,
            }),
      );
      yazilan.add(parca.soru_id);
    }
  }

  const yerlesim = yerlestir(sayfalar, (_, parca) => metinler.get(parca)?.yukseklik_mm);
  const ozgun = new Map(sayfalar.map((s) => [s.no, s]));
  return {
    isaret_no: baski.isaret_no,
    yazi_tipi: yaziTipiSec(baski.ayarlar),
    renkli_hece: baski.ayarlar.renkli_hece,
    harf_araligi: baski.ayarlar.harf_araligi,
    kalin_sayilar: baski.ayarlar.kalin_sayilar,
    sayfalar: yerlesim.map((cikti) => ({
      genislik_mm: cikti.genislik_mm,
      yukseklik_mm: cikti.yukseklik_mm,
      isaret: isaretYeri(cikti),
      ogeler: cikti.parcalar.flatMap(({ parca, kaynak_no, y_mm, yukseklik_mm }): CizimOgesi[] => {
        const kutu = { x_mm: parca.x_mm, y_mm, genislik_mm: parca.genislik_mm, yukseklik_mm };
        const metin = metinler.get(parca);
        if (metin === null) return [];
        if (metin) return [{ ...kutu, tur: "metin", metin }];
        const goruntu = goruntuler.get(kaynak_no);
        if (!goruntu) throw new Error(`${kaynak_no}. sayfanın görüntüsü yok.`);
        return [{ ...kutu, tur: "goruntu", src: kirp(ozgun.get(kaynak_no)!, parca, goruntu, kaynak, tuvalAc) }];
      }),
    })),
  };
}
