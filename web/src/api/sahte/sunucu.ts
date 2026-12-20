// Arka uç yokken istemcinin konuştuğu sahte sunucu. Yanıtlar sözleşmedeki biçimdedir.
// Durum tarayıcı sekmesinde tutulur; denetim yapılmaz, yalnızca hazır örnekler döner.
import { ApiHatasi } from "../hata";
import type { Api } from "../istemci";
import type { KagitSonucu, Ogrenci, Ogretmen, OkunanKagit, Soru, UyarlanmisKagit, UyarlanmisSoru } from "../tipler";
import {
  CEVIZ_DURDURULAN, baskiKur, durdurulanCeviz, gidenVeri, kagitlar as ornekKagitlar, ogrenciler as ornekOgrenciler, ogretmen as ornekOgretmen,
  ornekIslem, soruyuUyarla, varsayilanAyarlar,
} from "./veri";

interface Kayit {
  sonuc: KagitSonucu;
  olusturma: string;
  /** Uyarlama sürerken sırası gelen öğrenciler. */
  bekleyen: string[];
}

interface Durum {
  ogretmen: Ogretmen | null;
  ogrenciler: Ogrenci[];
  kagitlar: Kayit[];
  sayac: number;
  /** Karar verilene kadar duran işaretler; uyarlanmış kâğıt kimliğine göre. */
  isaretli?: string[];
}

const ANAHTAR = "sahte-durum";
const depo = () => (typeof sessionStorage === "undefined" ? null : sessionStorage);
const ilkDurum = (): Durum => ({
  ogretmen: null,
  ogrenciler: structuredClone(ornekOgrenciler),
  kagitlar: structuredClone(ornekKagitlar).map((k) => ({ ...k, bekleyen: [] })),
  sayac: 0,
});
let saklanan: Durum | null = null;

/** Sayfa yenilenince de kaldığı yerden sürsün diye sekmede saklanır. */
function durum(): Durum {
  saklanan ??= JSON.parse(depo()?.getItem(ANAHTAR) ?? "null") as Durum | null;
  return (saklanan ??= ilkDurum());
}
const kagitlar = () => durum().kagitlar;
const kaydet = () => depo()?.setItem(ANAHTAR, JSON.stringify(durum()));
export function sahteyiSifirla() {
  saklanan = null;
  depo()?.removeItem(ANAHTAR);
}

const bulunamadi = () => new ApiHatasi(404, "BULUNAMADI", "Kayıt bulunamadı.");
function bul<T>(deger: T | undefined): T {
  if (deger === undefined) throw bulunamadi();
  return deger;
}
const ogrenciBul = (id: string) => bul(durum().ogrenciler.find((o) => o.id === id));
function ogrenciyiDegistir(id: string, degisen: Partial<Ogrenci>) {
  const ogrenci = Object.assign(ogrenciBul(id), degisen);
  kaydet();
  return structuredClone(ogrenci);
}
/** Sahte girişte her e-posta ve parola kabul edilir; parola saklanmaz. */
function oturumAc(degisen: Partial<Ogretmen>) {
  const ogretmen = { ...ornekOgretmen, ...degisen };
  durum().ogretmen = ogretmen;
  kaydet();
  return { ...ogretmen };
}
const kagitBul = (id: string) => bul(kagitlar().find((k) => k.sonuc.kagit.id === id));
const uyarlanmisBul = (id: string) => {
  const { sonuc } = bul(kagitlar().find((k) => k.sonuc.uyarlanmis_kagitlar.some((u) => u.id === id)));
  return { sonuc, uk: bul(sonuc.uyarlanmis_kagitlar.find((u) => u.id === id)) };
};

const okunan = ({ sonuc: { kagit, sayfalar, sorular } }: Kayit): OkunanKagit =>
  structuredClone({
    kagit,
    sayfalar,
    sorular: sorular.map(({ asil_islem: _i, asil_cevap: _c, ...s }) => ({ ...s, elle_kontrol: s.atla })),
  });

const kagitDurumu = (uk: UyarlanmisKagit) =>
  uk.sorular.some((s) => s.durum === "durduruldu") ? "durduruldu" : "onaya_hazir";

/** Uyarlanmış soruyu değiştirir; kâğıdın varsa onayı düşer. */
function soruyuDegistir(id: string, degistir: (eski: UyarlanmisSoru, asil: Soru, uk: UyarlanmisKagit) => UyarlanmisSoru) {
  for (const { sonuc } of kagitlar()) {
    for (const uk of sonuc.uyarlanmis_kagitlar) {
      const i = uk.sorular.findIndex((s) => s.id === id);
      if (i < 0) continue;
      const eski = uk.sorular[i]!;
      const yeni = { ...degistir(eski, bul(sonuc.sorular.find((s) => s.id === eski.soru_id)), uk), id };
      uk.sorular[i] = yeni;
      uk.durum = kagitDurumu(uk);
      kaydet();
      return structuredClone(yeni);
    }
  }
  throw bulunamadi();
}

function ogrenciyeUyarla({ sonuc }: Kayit, ogrenciId: string) {
  const ogrenci = ogrenciBul(ogrenciId);
  const sira = sonuc.uyarlanmis_kagitlar.length + 1;
  const id = `uk-${sonuc.kagit.id}-${sira}`;
  const uk: UyarlanmisKagit = {
    id,
    ogrenci_id: ogrenciId,
    isaret: "□",
    isaret_no: sira,
    ayarlar: structuredClone(ogrenci.ayarlar),
    durum: "onaya_hazir",
    sorular: sonuc.sorular.filter((s) => !s.atla).map((s) => {
      const soru = soruyuUyarla(`${sonuc.kagit.id}-${sira}`, s, ogrenci.ayarlar.max_kelime);
      // İlk öğrencide ceviz sorusu durdurulmuş gelir; ikincide bir uyarı notu bulunur.
      if (s.id === "soru-1" && sira === 1) return { ...durdurulanCeviz(soru, CEVIZ_DURDURULAN), deneme: 3 };
      if (s.id === "soru-2" && sira === 2)
        return { ...soru, uyari_notu: "Asıl metindeki \"ikisinin\" sözcüğü yeni hâlinde yok. Anlam aynı mı, bakın." };
      return soru;
    }),
  };
  uk.durum = kagitDurumu(uk);
  sonuc.uyarlanmis_kagitlar.push(uk);
}

export const sahteApi: Api = {
  kayit: async ({ ad, eposta }) => oturumAc({ ad, eposta }),
  giris: async ({ eposta }) => oturumAc({ eposta }),
  cikis: async () => {
    durum().ogretmen = null;
    kaydet();
  },
  ben: async () => {
    const { ogretmen } = durum();
    if (!ogretmen) throw new ApiHatasi(401, "GIRIS_GEREKLI", "Önce giriş yapın.");
    return { ...ogretmen };
  },

  ogrenciler: async () => structuredClone({ ogrenciler: durum().ogrenciler }),
  ogrenciEkle: async ({ ad, sinif }) => {
    const ogrenci: Ogrenci = { id: `ogr-y${++durum().sayac}`, ad, sinif, ayarlar: { ...varsayilanAyarlar }, bep: null };
    durum().ogrenciler.push(ogrenci);
    kaydet();
    return structuredClone(ogrenci);
  },
  ogrenci: async (id) => structuredClone(ogrenciBul(id)),
  ogrenciDuzenle: async (id, istek) => ogrenciyiDegistir(id, istek),
  /** FR-06: öğrencinin ayarları, belgesi ve kâğıtları da silinir. */
  ogrenciSil: async (id) => {
    ogrenciBul(id);
    durum().ogrenciler = durum().ogrenciler.filter((o) => o.id !== id);
    for (const { sonuc } of kagitlar()) sonuc.uyarlanmis_kagitlar = sonuc.uyarlanmis_kagitlar.filter((u) => u.ogrenci_id !== id);
    kaydet();
  },
  ayarKaydet: async (id, istek) => ogrenciyiDegistir(id, { ayarlar: { ...ogrenciBul(id).ayarlar, ...istek } }),
  bepYukle: async (id, dosya) => {
    if (!/\.(pdf|docx)$/i.test(dosya.name)) throw new ApiHatasi(415, "DOSYA_TURU", "BEP belgesi yalnızca PDF veya Word (.docx) olabilir.");
    const bep = { dosya_adi: dosya.name, boyut: dosya.size, yukleme: new Date().toISOString() };
    ogrenciyiDegistir(id, { bep });
    return { ...bep };
  },
  bepIndir: async (id) => {
    if (!ogrenciBul(id).bep) throw bulunamadi();
    return new Blob(["Uydurma BEP belgesi"], { type: "application/pdf" });
  },
  bepSil: async (id) => void ogrenciyiDegistir(id, { bep: null }),

  kagitlar: async () => ({
    kagitlar: kagitlar().map(({ sonuc: { kagit, sorular, uyarlanmis_kagitlar }, olusturma }) => {
      const { ozgun_silinme: _, ...ust } = kagit;
      return { ...ust, soru_sayisi: sorular.length, ogrenci_sayisi: uyarlanmis_kagitlar.length, olusturma };
    }),
  }),
  kagitYukle: async ({ dosya, baslik, sinif }) => {
    const uzanti = dosya.name.split(".").at(-1)?.toLowerCase() ?? "";
    const kaynak = { docx: "docx", pdf: "pdf", jpg: "fotograf", jpeg: "fotograf", png: "fotograf", webp: "fotograf" }[uzanti] as
      | "docx" | "pdf" | "fotograf" | undefined;
    if (!kaynak) throw new ApiHatasi(415, "DOSYA_TURU", "Yalnızca fotoğraf (.jpg, .png, .webp), PDF veya Word (.docx) yüklenebilir.");
    // Hangi dosya seçilirse seçilsin uydurma örnek kâğıt "okunmuş" gibi döner.
    const ornek = structuredClone(ornekKagitlar.find((k) => k.sonuc.kagit.id === (kaynak === "docx" ? "kagit-003" : "kagit-001"))!);
    const simdi = new Date();
    const kayit: Kayit = {
      sonuc: {
        ...ornek.sonuc,
        kagit: {
          ...ornek.sonuc.kagit, id: `kagit-y${++durum().sayac}`, baslik, sinif, kaynak, durum: "metin_onayi",
          ozgun_silinme: new Date(simdi.getTime() + 24 * 3600_000).toISOString(),
        },
        sorular: ornek.sonuc.sorular.map((s) => ({ ...s, asil_islem: null, asil_cevap: null })),
        uyarlanmis_kagitlar: [],
      },
      olusturma: simdi.toISOString(),
      bekleyen: [],
    };
    kagitlar().unshift(kayit);
    kaydet();
    return okunan(kayit);
  },
  sorulariOnayla: async (id, istek) => {
    const kayit = kagitBul(id);
    const { sonuc } = kayit;
    if (sonuc.kagit.durum === "uyarlaniyor") throw new ApiHatasi(409, "UYARLANIYOR", "Uyarlama sürüyor. Bitmesini bekleyin.");
    const gelen = new Map(istek.sorular.map((s) => [s.id, s]));
    if (gelen.size !== sonuc.sorular.length || sonuc.sorular.some((s) => !gelen.has(s.id)))
      throw new ApiHatasi(422, "GECERSIZ_ALAN", "Soru listesi kâğıttakiyle aynı olmalı.");
    sonuc.sorular = sonuc.sorular.map((s) => ({ ...s, ...gelen.get(s.id), asil_islem: null, asil_cevap: null }));
    sonuc.uyarlanmis_kagitlar = [];
    sonuc.kagit.durum = "metin_onaylandi";
    kaydet();
    return okunan(kayit);
  },
  /** Uyarlama sürerken her sorguda bir öğrencinin kâğıdı biter. */
  kagit: async (id) => {
    const kayit = kagitBul(id);
    const { sonuc, bekleyen } = kayit;
    const yanit = structuredClone(sonuc);
    if (bekleyen.length > 0) {
      ogrenciyeUyarla(kayit, bekleyen.shift()!);
      const soruSayisi = sonuc.sorular.filter((s) => !s.atla).length;
      const toplam = soruSayisi * (sonuc.uyarlanmis_kagitlar.length + bekleyen.length);
      sonuc.ilerleme = { tamamlanan: soruSayisi * sonuc.uyarlanmis_kagitlar.length, toplam };
      if (bekleyen.length === 0) {
        sonuc.kagit.durum = "hazir";
        sonuc.ilerleme = null;
      }
      kaydet();
    }
    return yanit;
  },
  sayfaGorseli: async (gorsel) => {
    const yanit = await fetch(sahteGorselAdresi(gorsel));
    if (!yanit.ok) throw bulunamadi();
    return yanit.blob();
  },

  uyarla: async (id, ogrenciIdleri) => {
    const kayit = kagitBul(id);
    const { sonuc } = kayit;
    if (sonuc.kagit.durum === "metin_onayi") throw new ApiHatasi(409, "METIN_ONAYSIZ", "Önce okunan metni onaylayın.");
    if (sonuc.kagit.durum === "uyarlaniyor") throw new ApiHatasi(409, "UYARLANIYOR", "Uyarlama sürüyor. Bitmesini bekleyin.");
    sonuc.uyarlanmis_kagitlar = sonuc.uyarlanmis_kagitlar.filter((u) => !ogrenciIdleri.includes(u.ogrenci_id));
    sonuc.sorular = sonuc.sorular.map((s) => (s.atla ? s : { ...s, ...ornekIslem(s.id) }));
    sonuc.kagit.durum = "uyarlaniyor";
    sonuc.ilerleme = { tamamlanan: 0, toplam: ogrenciIdleri.length * sonuc.sorular.filter((s) => !s.atla).length };
    kayit.bekleyen = [...ogrenciIdleri];
    kaydet();
    return { kagit_id: id, durum: "uyarlaniyor" };
  },
  // Gerçek denetim sunucudadır. Burada yalnızca belgedeki "aldı" örneği durdurulmuş döner.
  soruDuzelt: async (id, { cumleler }) =>
    soruyuDegistir(id, (_, asil, uk) => {
      const soru = { ...soruyuUyarla("", asil, uk.ayarlar.max_kelime, cumleler), elle_duzeltildi: true };
      return asil.id === "soru-1" && /\saldı[\s.?!]/.test(cumleler.join(" ")) ? durdurulanCeviz(soru, cumleler) : soru;
    }),
  soruYenidenUret: async (id) => soruyuDegistir(id, (_, asil, uk) => soruyuUyarla("", asil, uk.ayarlar.max_kelime)),
  soruAsliKullan: async (id) =>
    soruyuDegistir(id, (_, asil, uk) => ({
      ...soruyuUyarla("", asil, uk.ayarlar.max_kelime, [asil.asil_metin]), asli_kullanildi: true,
    })),
  onayla: async (id) => {
    const { uk } = uyarlanmisBul(id);
    const durdurulan = uk.sorular.filter((s) => s.durum === "durduruldu").length;
    if (durdurulan > 0)
      throw new ApiHatasi(409, "DURDURULMUS_SORU_VAR",
        `Durdurulan ${durdurulan} soru var. Önce düzeltin, yeniden üretin veya asıl soruyu kullanın.`);
    uk.durum = "onaylandi";
    kaydet();
    return { id, durum: "onaylandi", onay_zamani: new Date().toISOString() };
  },
  baski: async (id) => {
    const { sonuc, uk } = uyarlanmisBul(id);
    if (uk.durum !== "onaylandi") throw new ApiHatasi(409, "KAGIT_ONAYSIZ", "Bu kâğıt henüz onaylanmadı. Önce onaylayın.");
    return structuredClone(baskiKur(sonuc, uk));
  },
  word: async (id) => {
    const { sonuc, uk } = uyarlanmisBul(id);
    if (uk.durum !== "onaylandi") throw new ApiHatasi(409, "KAGIT_ONAYSIZ", "Bu kâğıt henüz onaylanmadı. Önce onaylayın.");
    if (sonuc.kagit.kaynak !== "docx") throw new ApiHatasi(409, "WORD_DEGIL", "Bu kâğıt Word dosyasından gelmedi.");
    return new Blob(["Uydurma Word çıktısı"], {
      type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    });
  },

  // Kural tablosu sunucudadır (app/oneri). Burada yalnızca iki yol vardır: öneri ve mesaj.
  oneriAl: async (id, istek) => {
    const { uk } = uyarlanmisBul(id);
    const gelen = new Map(istek.isaretler.map((i) => [i.soru_id, i.sonuc]));
    if (gelen.size !== uk.sorular.length || uk.sorular.some((s) => !gelen.has(s.soru_id)))
      throw new ApiHatasi(422, "GECERSIZ_ALAN", "Her soruyu bir kez doğru, yanlış veya boş diye işaretleyin.");
    durum().isaretli = [...(durum().isaretli ?? []), id];
    kaydet();
    const simdiki = ogrenciBul(uk.ogrenci_id).ayarlar.max_kelime;
    const bos = [...gelen.values()].includes("bos");
    return {
      uyarlanmis_kagit_id: id,
      isaretler: uk.sorular.map((s) => ({
        soru_id: s.soru_id, sonuc: gelen.get(s.soru_id)!, en_uzun_cumle: s.denetim.cumle_uzunlugu.en_uzun,
      })),
      oneri: bos && simdiki > 6
        ? {
            ayar: "max_kelime", simdiki, onerilen: simdiki === 10 ? 8 : 6,
            gerekce: "Boş kalan soruların cümleleri sınıra yakın uzunlukta.",
          }
        : null,
      mesaj: bos && simdiki > 6 ? null : "Bu işaretlere göre bir ayar değişikliği önerilmiyor.",
      durum: "ogretmen_onayi_bekliyor",
    };
  },
  oneriKarari: async (id, kabul) => {
    const { uk } = uyarlanmisBul(id);
    if (!durum().isaretli?.includes(id)) throw new ApiHatasi(409, "ISARET_YOK", "Önce soruları işaretleyin.");
    durum().isaretli = durum().isaretli!.filter((i) => i !== id);
    const ogrenci = ogrenciBul(uk.ogrenci_id);
    const uygulanir = kabul && ogrenci.ayarlar.max_kelime > 6;
    if (uygulanir) ogrenci.ayarlar = { ...ogrenci.ayarlar, max_kelime: ogrenci.ayarlar.max_kelime === 10 ? 8 : 6 };
    kaydet();
    return { durum: uygulanir ? "kabul_edildi" : "reddedildi", ayarlar: { ...ogrenci.ayarlar } };
  },

  gidenVeri: async () => structuredClone(gidenVeri),
};

/** Sözleşmedeki görüntü yolunu `public/sahte/` altındaki uydurma sayfaya eşler. */
export function sahteGorselAdresi(gorsel: string): string {
  const es = /^\/api\/v1\/kagitlar\/([^/]+)\/sayfalar\/(\d+)$/.exec(gorsel);
  if (!es) throw bulunamadi();
  return `/sahte/${es[1]}-${es[2]}.png`;
}
