import type { CSSProperties } from "react";

/** public/simge içindeki Figma simgeleri ve kendi ölçüleri (px). */
const BOY = {
  "ara": 18, "arti": 28, "arti-kucuk": 14, "asagi": 15, "belge": 17, "belge-yukle": 20, "bilgi": 17, "bilgi-kutu": 16,
  "carpi": 16, "cop": 16, "durdu": 15, "eksi": 14, "geri": 18, "geri-al": 16, "gorsel": 20, "gorunum": 18, "gunes": 18, "kalem": 16,
  "kalem-kucuk": 14, "kamera": 20, "kilit": 16, "kilit-korundu": 15, "kilit-not": 19, "kilit-onay": 18, "kisi": 15,
  "kopru": 22, "sayfa": 16, "tik": 18, "tik-adim": 14, "tik-kutu": 12, "tik-sekme": 15, "uyari": 17, "uyari-buyuk": 20,
  "yazici": 17, "yenile": 16,
} as const;
export type SimgeAdi = keyof typeof BOY;

/** Simge, yazının rengini alır (maske): koyu ve yüksek kontrast temalarda da görünür. */
export function Simge({ ad, className = "" }: { ad: SimgeAdi; className?: string }) {
  const stil = { "--simge": `url(/simge/${ad}.svg)`, "--boy": `${BOY[ad]}px` } as CSSProperties;
  return <span aria-hidden className={`simge ${className}`} style={stil} />;
}
