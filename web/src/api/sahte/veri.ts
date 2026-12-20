// Uydurma örnek veriler. Gerçek öğrenci, okul veya kitap sorusu içermez.
import type {
  Ayarlar, Baski, Denetim, GidenVeri, Kagit, KagitSonucu, Ogrenci, Ogretmen, Sayfa, Soru, UyarlanmisKagit, UyarlanmisSoru,
} from "../tipler";
import metinler from "./metinler.json";
import sayfalar from "./sayfalar.json";

type KagitId = keyof typeof metinler;

export const ogretmen: Ogretmen = { id: "ogretmen-1", ad: "Örnek Öğretmen", eposta: "ogretmen@ornek.test" };

const ayar = (degisen: Partial<Ayarlar>): Ayarlar => ({
  profil: "okuma_destegi",
  max_kelime: 10,
  yazi_tipi: "arial",
  punto: 14,
  satir_araligi: 1.5,
  renkli_hece: false,
  opendyslexic: false,
  harf_araligi: false,
  kalin_sayilar: false,
  cumle_boslugu: false,
  ...degisen,
});

export const varsayilanAyarlar = ayar({});

export const ogrenciler: Ogrenci[] = [
  {
    id: "ogr-a",
    ad: "Öğrenci A",
    sinif: 3,
    ayarlar: ayar({}),
    bep: { dosya_adi: "bep-ornek.pdf", boyut: 48213, yukleme: "2026-12-19T10:00:00Z" },
  },
  { id: "ogr-b", ad: "Öğrenci B", sinif: 3, ayarlar: ayar({ max_kelime: 6, punto: 16 }), bep: null },
];

/** soru → [işlem, cevap, ogr-a cümleleri, ogr-b cümleleri] */
type Uyarlama = [islem: string, cevap: string, a: string[], b: string[]];
const uyarlamalar: Record<string, Uyarlama> = {
  "soru-1": ["48 - 15", "33",
    ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"],
    ["Ali'nin 48 cevizi var.", "Kardeşine 15 ceviz verdi.", "Kaç cevizi kaldı?"]],
  "soru-2": ["24 + 18", "42",
    ["Şule'nin 24 kırmızı balonu var.", "İrem'in 18 mavi balonu var.", "İkisinin toplam kaç balonu var?"],
    ["Şule'nin 24 kırmızı balonu var.", "İrem'in 18 mavi balonu var.", "Toplam kaç balon var?"]],
  "soru-3": ["36 - 9", "27",
    ["Otobüste 36 yolcu vardı.", "İlk durakta 9 yolcu indi.", "Otobüste kaç yolcu kaldı?"],
    ["Otobüste 36 yolcu vardı.", "İlk durakta 9 yolcu indi.", "Otobüste kaç yolcu kaldı?"]],
  "soru-5": ["6 * 4 / 3", "8",
    ["Çiğdem tahtada bir işlem gördü.", "İşlem şöyle: 6 × 4 ÷ 3", "İşlemin sonucu Işıl'ın yaşına eşit.", "Işıl kaç yaşında?"],
    ["Çiğdem tahtada bir işlem gördü.", "İşlem: 6 × 4 ÷ 3", "Sonuç, Işıl'ın yaşına eşit.", "Işıl kaç yaşında?"]],
  "soru-21": ["125 - 48", "77",
    ["Bir çiftçi 125 elma topladı.", "Pazarda 48 elma sattı.", "Geriye kaç elması kaldı?"],
    ["Bir çiftçi 125 elma topladı.", "48 elmayı pazarda sattı.", "Kaç elması kaldı?"]],
  "soru-22": ["45 - 17", "28",
    ["Doğa Parkı'nın tabelasında 45 AĞAÇ yazıyor.", "Bu ağaçların 17'si çam.", "Çam olmayan kaç ağaç var?"],
    ["Doğa Parkı'nda 45 AĞAÇ var.", "Ağaçların 17'si çam.", "Çam olmayan kaç ağaç var?"]],
  "soru-23": ["8 * 5 / 4", "10",
    ["5 kutu var.", "Her kutuda 8 kalem var.", "Kalemler 4 öğrenciye eşit paylaştırılıyor.", "Her öğrenciye kaç kalem düşer?"],
    ["5 kutu var.", "Her kutuda 8 kalem var.", "4 öğrenci kalemleri eşit paylaşıyor.", "Her öğrenciye kaç kalem düşer?"]],
  "soru-24": ["12 * 3", "36",
    ["Bir sepette 12 yumurta var.", "3 sepette toplam kaç yumurta var?"],
    ["Bir sepette 12 yumurta var.", "3 sepette toplam kaç yumurta var?"]],
  "soru-25": ["60 / 10", "6",
    ["Ömer'in kitabı 60 sayfa.", "Ömer her gün 10 sayfa okuyor.", "Kitabı kaç günde bitirir?"],
    ["Ömer'in kitabı 60 sayfa.", "Her gün 10 sayfa okuyor.", "Kitabı kaç günde bitirir?"]],
  "soru-26": ["50 - 35", "15",
    ["Pınar'ın 50 lirası var.", "35 liraya bir defter aldı.", "Geriye kaç lirası kaldı?"],
    ["Pınar'ın 50 lirası var.", "35 liraya defter aldı.", "Kaç lirası kaldı?"]],
  "soru-31": ["28 - 13", "15",
    ["Bir sınıfta 28 öğrenci var.", "13 öğrenci kız.", "Sınıfta kaç erkek öğrenci var?"],
    ["Sınıfta 28 öğrenci var.", "13 öğrenci kız.", "Kaç erkek öğrenci var?"]],
};

const kelimeSayisi = (cumle: string) => cumle.split(" ").length;

function uyarlanmisSoru(no: string, soru: Soru, cumleler: string[] | null, sinir: number): UyarlanmisSoru {
  const metin = cumleler ?? [soru.asil_metin];
  const sayilar = soru.asil_metin.match(/\d+/g) ?? [];
  const enUzun = Math.max(...metin.map(kelimeSayisi));
  const denetim: Denetim = {
    sayilar: { gecti: true, asil: sayilar, yeni: metin.join(" ").match(/\d+/g) ?? [] },
    islem: { gecti: true, asil: soru.asil_islem, yeni: soru.asil_islem },
    cevap: { gecti: true, asil: soru.asil_cevap, yeni: soru.asil_cevap },
    olumsuzluk_kosul: { gecti: true, eksik: [], fazla: [] },
    siklar: { gecti: true },
    cumle_uzunlugu: { gecti: enUzun <= sinir, sinir, en_uzun: enUzun },
  };
  return {
    id: `us-${no}-${soru.id}`,
    soru_id: soru.id,
    cumleler: metin,
    islem: soru.asil_islem,
    cevap: soru.asil_cevap,
    denetim,
    uyari_notu: null,
    deneme: 1,
    elle_duzeltildi: false,
    asli_kullanildi: cumleler === null,
    durum: "gecti",
    gerekce: null,
  };
}

/** docs/11-ornek-json.md, bölüm 5: "verdi" yerine "aldı". Sayı kontrolü geçer, işlem ve cevap durdurur. */
export const CEVIZ_DURDURULAN = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşinden aldı.", "Kaç cevizi oldu?"];

export function durdurulanCeviz(soru: UyarlanmisSoru, cumleler: string[]): UyarlanmisSoru {
  return {
    ...soru,
    cumleler,
    islem: "48 + 15",
    cevap: "63",
    denetim: {
      ...soru.denetim,
      islem: { gecti: false, asil: "48 - 15", yeni: "48 + 15" },
      cevap: { gecti: false, asil: "33", yeni: "63" },
    },
    asli_kullanildi: false,
    durum: "durduruldu",
    gerekce: "İşlem değişti: asıl soruda 48 - 15 = 33, yeni hâlinde 48 + 15 = 63.",
  };
}

/** Örnek uyarlama: 6 kelime sınırında `b`, diğerlerinde `a` metni. */
export function soruyuUyarla(onEk: string, soru: Soru, sinir: number, cumleler?: string[]): UyarlanmisSoru {
  return uyarlanmisSoru(onEk, soru, cumleler ?? uyarlamalar[soru.id]?.[sinir === 6 ? 3 : 2] ?? null, sinir);
}

export function ornekIslem(soruId: string) {
  const uyarlama = uyarlamalar[soruId];
  return { asil_islem: uyarlama?.[0] ?? null, asil_cevap: uyarlama?.[1] ?? null };
}

function kagitKur(
  id: string, baslik: string, sinif: number, kaynak: Kagit["kaynak"], olusturma: string, silinme: string, metin = id as KagitId,
) {
  const sorular: Soru[] = metinler[metin].map((m, i) => {
    const uyarlama = uyarlamalar[m.id];
    return {
      ...m,
      sira: i + 1,
      atla: !uyarlama,
      asil_islem: uyarlama?.[0] ?? null,
      asil_cevap: uyarlama?.[1] ?? null,
    };
  });
  const uyarlanmis: UyarlanmisKagit[] = ogrenciler.map((ogrenci, i) => ({
    id: `uk-${id}-${i + 1}`,
    ogrenci_id: ogrenci.id,
    isaret: "□",
    isaret_no: i + 1,
    ayarlar: ogrenci.ayarlar,
    durum: "onaylandi",
    sorular: sorular
      .filter((s) => !s.atla)
      .map((s) => {
        const onEk = `${id}-${i + 1}`;
        // Hazır örnekte bir sorunun asıl hâli kullanılmıştır.
        return s.id === "soru-3" && i === 0
          ? { ...soruyuUyarla(onEk, s, ogrenci.ayarlar.max_kelime, [s.asil_metin]), asli_kullanildi: true }
          : soruyuUyarla(onEk, s, ogrenci.ayarlar.max_kelime);
      }),
  }));
  const sonuc: KagitSonucu = {
    surum: "1.0",
    kagit: { id, baslik, sinif, ders: "matematik", kaynak, durum: "hazir", ozgun_silinme: silinme },
    sayfalar: ((sayfalar as Record<string, unknown>)[id] as Sayfa[] | undefined) ?? null,
    sorular,
    uyarlanmis_kagitlar: uyarlanmis,
    ilerleme: null,
    uretim: { saglayici: "SECILMEDI", model: "SECILMEDI" },
  };
  return { sonuc, olusturma };
}

/** Yeniden eskiye. */
export const kagitlar = [
  kagitKur("kagit-003", "Word'den Gelen Kâğıt", 4, "docx", "2026-12-19T10:15:00Z", "2026-12-20T10:15:00Z"),
  kagitKur("kagit-002", "Dört İşlem Problemleri", 4, "pdf", "2026-12-19T10:10:00Z", "2026-12-20T10:10:00Z"),
  kagitKur("kagit-001", "Karışık Problemler", 3, "fotograf", "2026-12-19T10:05:00Z", "2026-12-20T10:05:00Z"),
  // Özgün dosyasının süresi dolmuş kâğıt: `sayfalar` null gelir.
  kagitKur("kagit-000", "Süresi Dolmuş Kâğıt", 4, "pdf", "2026-12-17T09:00:00Z", "2026-12-18T09:00:00Z", "kagit-002"),
];

export function baskiKur({ kagit, sorular }: KagitSonucu, uk: UyarlanmisKagit): Baski {
  return {
    kagit: { id: kagit.id, baslik: kagit.baslik, sinif: kagit.sinif },
    isaret: uk.isaret,
    isaret_no: uk.isaret_no,
    ayarlar: uk.ayarlar,
    sorular: sorular.map((s) => {
      const yeni = uk.sorular.find((u) => u.soru_id === s.id);
      const degisti = !s.atla && !!yeni && !yeni.asli_kullanildi;
      return { soru_id: s.id, sira: s.sira, etiket: s.etiket, degisti, cumleler: degisti ? yeni.cumleler : null };
    }),
  };
}

/** Sunucudaki gibi: görevin JSON gövdesi (docs/11 bölüm 1). */
const sahteGidenMetin = JSON.stringify({
  gorev: "uyarlama",
  soru_metni: metinler["kagit-001"][0]!.asil_metin,
  siklar: null,
  ayarlar: { max_kelime: 10 },
});
const sahteGidenBayt = new TextEncoder().encode(sahteGidenMetin).length;

export const gidenVeri: GidenVeri = {
  toplam_bayt: sahteGidenBayt,
  kayitlar: [
    {
      zaman: "2026-12-19T10:06:00Z",
      amac: "uyarlama",
      giden_metin: sahteGidenMetin,
      giden_bayt: sahteGidenBayt,
      model: "SECILMEDI",
    },
  ],
};
