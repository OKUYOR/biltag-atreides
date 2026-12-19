// Özgün sayfa görüntüsünden parçaları keser. PDF'ten gelen sayfa kayıpsız PNG olarak
// kalır; fotoğraf JPEG olur, çünkü gürültülü bir sayfa PNG ile 17 MB tutabiliyor. Bütün sayfa PDF'e konmaz:
// yoksa değişen sorunun eski hâli dosyanın içinde gizli kalırdı.
import type { Kaynak, Parca, Sayfa } from "../api/tipler";

/** Tarayıcıdaki canvas ile testteki @napi-rs/canvas'ın ortak kısmı. */
export interface Tuval {
  getContext(tur: "2d"): {
    drawImage(g: never, sx: number, sy: number, sg: number, sy2: number, x: number, y: number, g2: number, y2: number): void;
  } | null;
  toDataURL(tur: "image/png"): string;
  toDataURL(tur: "image/jpeg", kalite: number): string;
}
export type TuvalAc = (genislik: number, yukseklik: number) => Tuval;
export interface SayfaGoruntusu {
  width: number;
  height: number;
}

/** Parçanın görüntüdeki piksel dikdörtgeni. */
export function pikselAlani(sayfa: Sayfa, parca: Parca, g: SayfaGoruntusu) {
  const sx = g.width / sayfa.genislik_mm;
  const sy = g.height / sayfa.yukseklik_mm;
  const x = Math.max(0, Math.round(parca.x_mm * sx));
  const y = Math.max(0, Math.round(parca.y_mm * sy));
  return {
    x,
    y,
    genislik: Math.max(1, Math.min(g.width, Math.round((parca.x_mm + parca.genislik_mm) * sx)) - x),
    yukseklik: Math.max(1, Math.min(g.height, Math.round((parca.y_mm + parca.yukseklik_mm) * sy)) - y),
  };
}

const JPEG_KALITE = 0.9;

export function kirp(sayfa: Sayfa, parca: Parca, goruntu: SayfaGoruntusu, kaynak: Kaynak, tuvalAc: TuvalAc): string {
  const a = pikselAlani(sayfa, parca, goruntu);
  const tuval = tuvalAc(a.genislik, a.yukseklik);
  const c = tuval.getContext("2d");
  if (!c) throw new Error("Görüntü işlenemedi.");
  c.drawImage(goruntu as never, a.x, a.y, a.genislik, a.yukseklik, 0, 0, a.genislik, a.yukseklik);
  return kaynak === "fotograf" ? tuval.toDataURL("image/jpeg", JPEG_KALITE) : tuval.toDataURL("image/png");
}
