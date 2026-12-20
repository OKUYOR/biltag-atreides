import type { Ayarlar, AyarIstegi } from "../api/tipler";

/** Kâğıda basılan yazı tipleri. Arial ve Verdana dağıtılamadığı için açık lisanslı benzerleri kullanılır. */
// OpenDyslexic 2.020 bilerek seçildi: yeni sürümler renkli yazı tipidir (COLR), PDF'e harfleri boş basılır.
export const YAZI_TIPLERI = {
  arial: { aile: "Liberation Sans", yol: "/yazi-tipi/LiberationSans-Regular.ttf", kalin: "/yazi-tipi/LiberationSans-Bold.ttf" },
  verdana: { aile: "DejaVu Sans", yol: "/yazi-tipi/DejaVuSans.ttf", kalin: "/yazi-tipi/DejaVuSans-Bold.ttf" },
  opendyslexic: { aile: "OpenDyslexic", yol: "/yazi-tipi/OpenDyslexic-Regular.otf", kalin: "/yazi-tipi/OpenDyslexic-Bold.otf" },
} as const;
export type KagitYaziTipi = keyof typeof YAZI_TIPLERI;

/** OpenDyslexic açıksa seçilen yazı tipinin yerine geçer. */
export const yaziTipiSec = (ayar: Pick<Ayarlar, "yazi_tipi" | "opendyslexic">): KagitYaziTipi =>
  ayar.opendyslexic ? "opendyslexic" : ayar.yazi_tipi;

/** docs/05: kelime sınırı dışındaki ayarlar varsayılandan saparsa kâğıt sınıfınkinden farklı görünür. */
export const farkliGorunur = (a: AyarIstegi) =>
  a.yazi_tipi !== "arial" || a.punto !== 14 || a.satir_araligi !== 1.5 || a.renkli_hece || a.opendyslexic || a.harf_araligi || a.kalin_sayilar || a.cumle_boslugu;
