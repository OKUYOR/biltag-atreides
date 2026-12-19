import type { HataYaniti } from "./tipler";

/** Sunucunun sözleşmedeki `{hata: {kod, mesaj}}` yanıtı. `mesaj` öğretmene gösterilebilir. */
export class ApiHatasi extends Error {
  readonly durum: number;
  readonly kod: string;

  constructor(durum: number, kod: string, mesaj: string) {
    super(mesaj);
    this.name = "ApiHatasi";
    this.durum = durum;
    this.kod = kod;
  }
}

/** Bağlantı veya model hatası: aynı istek biraz sonra geçebilir, "Yeniden dene" gösterilir. */
export const gecici = (h: unknown) => h instanceof ApiHatasi && [0, 429, 502, 503, 504].includes(h.durum);

export async function hatayaCevir(yanit: Response): Promise<ApiHatasi> {
  const govde = (await yanit.json().catch(() => null)) as Partial<HataYaniti> | null;
  const hata = govde?.hata;
  return hata
    ? new ApiHatasi(yanit.status, hata.kod, hata.mesaj)
    : new ApiHatasi(yanit.status, "BILINMEYEN", "Beklenmeyen bir hata oldu. Yeniden deneyin.");
}
