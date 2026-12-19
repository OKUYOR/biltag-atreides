// Arka uç yokken istemcinin konuştuğu sahte yanıtlar. Her uç sözleşmedeki biçimde
// sabit bir yanıt döner; değişiklikler saklanmaz.
import { ApiHatasi } from "../hata";
import type { Api } from "../istemci";
import type { OkunanKagit, UyarlanmisSoru } from "../tipler";
import { baskiKur, gidenVeri, kagitlar, ogrenciler, ogretmen } from "./veri";

const bulunamadi = () => new ApiHatasi(404, "BULUNAMADI", "Kayıt bulunamadı.");

function bul<T>(deger: T | undefined): T {
  if (deger === undefined) throw bulunamadi();
  return structuredClone(deger);
}
const ogrenciBul = (id: string) => bul(ogrenciler.find((o) => o.id === id));
const kagitBul = (id: string) => bul(kagitlar.find((k) => k.sonuc.kagit.id === id)?.sonuc);
const uyarlanmisBul = (id: string) => {
  const sonuc = bul(kagitlar.find((k) => k.sonuc.uyarlanmis_kagitlar.some((u) => u.id === id))?.sonuc);
  return { sonuc, uk: bul(sonuc.uyarlanmis_kagitlar.find((u) => u.id === id)) };
};
const soruBul = (id: string): UyarlanmisSoru =>
  bul(kagitlar.flatMap((k) => k.sonuc.uyarlanmis_kagitlar).flatMap((u) => u.sorular).find((s) => s.id === id));

const okunan = (id: string, durum: "metin_onayi" | "metin_onaylandi"): OkunanKagit => {
  const { kagit, sayfalar, sorular } = kagitBul(id);
  return {
    kagit: { ...kagit, durum },
    sayfalar,
    sorular: sorular.map(({ asil_islem: _i, asil_cevap: _c, ...s }) => ({ ...s, elle_kontrol: false })),
  };
};

export const sahteApi: Api = {
  kayit: async () => ogretmen,
  giris: async () => ogretmen,
  cikis: async () => undefined,
  ben: async () => ogretmen,

  ogrenciler: async () => structuredClone({ ogrenciler }),
  ogrenciEkle: async (istek) => ({ ...ogrenciBul("ogr-a"), id: "ogr-yeni", bep: null, ...istek }),
  ogrenci: async (id) => ogrenciBul(id),
  ogrenciDuzenle: async (id, istek) => ({ ...ogrenciBul(id), ...istek }),
  ogrenciSil: async (id) => void ogrenciBul(id),
  ayarKaydet: async (id, istek) => {
    const ogrenci = ogrenciBul(id);
    return { ...ogrenci, ayarlar: { ...ogrenci.ayarlar, ...istek } };
  },
  bepYukle: async (id, dosya) => {
    ogrenciBul(id);
    return { dosya_adi: dosya.name, boyut: dosya.size, yukleme: "2026-12-19T10:00:00Z" };
  },
  bepIndir: async (id) => {
    if (!ogrenciBul(id).bep) throw bulunamadi();
    return new Blob(["Uydurma BEP belgesi"], { type: "application/pdf" });
  },
  bepSil: async (id) => void ogrenciBul(id),

  kagitlar: async () => ({
    kagitlar: kagitlar.map(({ sonuc: { kagit, sorular, uyarlanmis_kagitlar }, olusturma }) => {
      const { ozgun_silinme: _, ...ust } = kagit;
      return { ...ust, soru_sayisi: sorular.length, ogrenci_sayisi: uyarlanmis_kagitlar.length, olusturma };
    }),
  }),
  kagitYukle: async () => okunan("kagit-001", "metin_onayi"),
  sorulariOnayla: async (id, istek) => {
    const sonuc = okunan(id, "metin_onaylandi");
    const gelen = new Map(istek.sorular.map((s) => [s.id, s]));
    if (gelen.size !== sonuc.sorular.length || sonuc.sorular.some((s) => !gelen.has(s.id)))
      throw new ApiHatasi(422, "GECERSIZ_ALAN", "Soru listesi kâğıttakiyle aynı olmalı.");
    return { ...sonuc, sorular: sonuc.sorular.map((s) => ({ ...s, ...gelen.get(s.id) })) };
  },
  kagit: async (id) => kagitBul(id),
  sayfaGorseli: async (gorsel) => {
    const yanit = await fetch(sahteGorselAdresi(gorsel));
    if (!yanit.ok) throw bulunamadi();
    return yanit.blob();
  },

  uyarla: async (id) => ({ kagit_id: kagitBul(id).kagit.id, durum: "uyarlaniyor" }),
  soruDuzelt: async (id, istek) => ({ ...soruBul(id), ...istek, elle_duzeltildi: true }),
  soruYenidenUret: async (id) => soruBul(id),
  soruAsliKullan: async (id) => {
    const soru = soruBul(id);
    const asil = bul(kagitlar.flatMap((k) => k.sonuc.sorular).find((s) => s.id === soru.soru_id));
    return { ...soru, cumleler: [asil.asil_metin], asli_kullanildi: true };
  },
  onayla: async (id) => ({ id: uyarlanmisBul(id).uk.id, durum: "onaylandi", onay_zamani: "2026-12-19T10:12:00Z" }),
  baski: async (id) => {
    const { sonuc, uk } = uyarlanmisBul(id);
    return baskiKur(sonuc, uk);
  },
  word: async (id) => {
    if (uyarlanmisBul(id).sonuc.kagit.kaynak !== "docx")
      throw new ApiHatasi(409, "WORD_DEGIL", "Bu kâğıt Word dosyasından gelmedi.");
    return new Blob(["Uydurma Word çıktısı"], {
      type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    });
  },

  oneriAl: async (id, istek) => {
    const { uk } = uyarlanmisBul(id);
    return {
      uyarlanmis_kagit_id: id,
      isaretler: istek.isaretler.map((i) => ({
        ...i,
        en_uzun_cumle: uk.sorular.find((s) => s.soru_id === i.soru_id)?.denetim.cumle_uzunlugu.en_uzun ?? 0,
      })),
      oneri: {
        ayar: "max_kelime",
        simdiki: 10,
        onerilen: 8,
        gerekce: "Boş kalan 2 sorunun ikisinde de 9 veya daha çok kelimelik cümle var.",
      },
      mesaj: null,
      durum: "ogretmen_onayi_bekliyor",
    };
  },
  oneriKarari: async (id, kabul) => {
    const { uk } = uyarlanmisBul(id);
    return kabul
      ? { durum: "kabul_edildi", ayarlar: { ...uk.ayarlar, max_kelime: 8 } }
      : { durum: "reddedildi", ayarlar: uk.ayarlar };
  },

  gidenVeri: async () => structuredClone(gidenVeri),
};

/** Sözleşmedeki görüntü yolunu `public/sahte/` altındaki uydurma sayfaya eşler. */
export function sahteGorselAdresi(gorsel: string): string {
  const es = /^\/api\/v1\/kagitlar\/([^/]+)\/sayfalar\/(\d+)$/.exec(gorsel);
  if (!es) throw bulunamadi();
  return `/sahte/${es[1]}-${es[2]}.png`;
}
