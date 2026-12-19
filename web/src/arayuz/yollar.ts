/** Seçilen öğrencilerin kimlikleri adreste taşınır; sayfa yenilenince kaybolmaz. Adları yazılmaz. */
export const metinYolu = (kagitId: string, ogrenciIdleri: string[] = []) => {
  const sorgu = new URLSearchParams(ogrenciIdleri.map((id) => ["ogrenci", id])).toString();
  return `/kagit/${encodeURIComponent(kagitId)}/metin${sorgu ? `?${sorgu}` : ""}`;
};
export const karsilastirYolu = (kagitId: string) => `/kagit/${encodeURIComponent(kagitId)}/karsilastir`;
