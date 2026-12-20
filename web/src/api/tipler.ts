// docs/11-ornek-json.md, bölüm 4-13. Alan eklemek veya değiştirmek gerekirse önce o belge değişir.

export type Punto = 14 | 16 | 18;
export type MaxKelime = 4 | 6 | 8 | 10 | 12;
export type YaziTipi = "arial" | "verdana";

// ---- 7. Hata ----
export interface HataYaniti {
  hata: { kod: string; mesaj: string };
}

// ---- 8. Hesap ----
export interface KayitIstegi {
  ad: string;
  eposta: string;
  parola: string;
}
export type GirisIstegi = Omit<KayitIstegi, "ad">;
export interface Ogretmen {
  id: string;
  ad: string;
  eposta: string;
}

// ---- 9. Öğrenciler ----
export interface AyarIstegi {
  max_kelime: MaxKelime;
  yazi_tipi: YaziTipi;
  punto: Punto;
  renkli_hece: boolean;
  opendyslexic: boolean;
  /** 1,5 veya 2. */
  satir_araligi: number;
  harf_araligi: boolean;
  kalin_sayilar: boolean;
  cumle_boslugu: boolean;
}
export interface Ayarlar extends AyarIstegi {
  profil: "okuma_destegi";
}
export interface BepBelgesi {
  dosya_adi: string;
  boyut: number;
  yukleme: string;
}
export interface Ogrenci {
  id: string;
  ad: string;
  sinif: number;
  ayarlar: Ayarlar;
  bep: BepBelgesi | null;
}
export interface OgrenciIstegi {
  ad: string;
  sinif: number;
}
export interface OgrenciListesi {
  ogrenciler: Ogrenci[];
}

// ---- 4 ve 10. Kâğıt, sayfa, parça ----
export type KagitDurumu = "metin_onayi" | "metin_onaylandi" | "uyarlaniyor" | "hazir";
export type Kaynak = "fotograf" | "docx" | "pdf";

export interface Kagit {
  id: string;
  baslik: string;
  sinif: number;
  ders: "matematik";
  kaynak: Kaynak;
  durum: KagitDurumu;
  ozgun_silinme: string | null;
}

interface ParcaOrtak {
  id: string;
  x_mm: number;
  y_mm: number;
  genislik_mm: number;
  yukseklik_mm: number;
  sabit: boolean;
}
export interface KoruParcasi extends ParcaOrtak {
  tur: "koru";
}
export interface SoruParcasi extends ParcaOrtak {
  tur: "soru";
  soru_id: string;
  ozgun_punto: number;
}
export type Parca = KoruParcasi | SoruParcasi;

export interface Sayfa {
  no: number;
  genislik_mm: number;
  yukseklik_mm: number;
  gorsel: string;
  parcalar: Parca[];
}

export interface KagitOzeti {
  id: string;
  baslik: string;
  sinif: number;
  ders: "matematik";
  kaynak: Kaynak;
  durum: KagitDurumu;
  soru_sayisi: number;
  ogrenci_sayisi: number;
  olusturma: string;
}
export interface KagitListesi {
  kagitlar: KagitOzeti[];
}

interface SoruOrtak {
  id: string;
  sira: number;
  etiket: string;
  asil_metin: string;
  siklar: string[] | null;
  atla: boolean;
}
export interface OkunanSoru extends SoruOrtak {
  elle_kontrol: boolean;
}
export interface OkunanKagit {
  kagit: Kagit;
  sayfalar: Sayfa[] | null;
  sorular: OkunanSoru[];
}
export interface SoruOnayIstegi {
  sorular: { id: string; asil_metin: string; atla: boolean }[];
}

// ---- 4, 5 ve 11. Uyarlama ----
export interface Soru extends SoruOrtak {
  asil_islem: string | null;
  asil_cevap: string | null;
}
export interface Karsilastirma {
  gecti: boolean;
  asil: string | null;
  yeni: string | null;
  /** Cevap görsele bağlı, karşılaştırma yapılmadı: `gecti` burada "doğru" demek değildir. */
  hesaplanmadi?: boolean;
}
export interface Denetim {
  sayilar: { gecti: boolean; asil: string[]; yeni: string[] };
  islem: Karsilastirma;
  cevap: Karsilastirma;
  olumsuzluk_kosul: { gecti: boolean; eksik: string[]; fazla: string[] };
  siklar: { gecti: boolean };
  cumle_uzunlugu: { gecti: boolean; sinir: number; en_uzun: number };
  /** Yalnızca cevabı hesaplanamayan soruda: görsele gönderme ve öncüller korundu mu. */
  gonderme?: { gecti: boolean; eksik: string[]; asil_oncul: string[]; yeni_oncul: string[] };
}
export interface UyarlanmisSoru {
  id: string;
  soru_id: string;
  cumleler: string[];
  islem: string | null;
  cevap: string | null;
  denetim: Denetim;
  uyari_notu: string | null;
  deneme: number;
  elle_duzeltildi: boolean;
  asli_kullanildi: boolean;
  durum: "gecti" | "durduruldu";
  gerekce: string | null;
}
export interface UyarlanmisKagit {
  id: string;
  ogrenci_id: string;
  isaret: "□";
  isaret_no: number;
  ayarlar: Ayarlar;
  durum: "onaya_hazir" | "durduruldu" | "onaylandi";
  sorular: UyarlanmisSoru[];
}
export interface KagitSonucu {
  surum: "1.0";
  kagit: Kagit;
  sayfalar: Sayfa[] | null;
  sorular: Soru[];
  uyarlanmis_kagitlar: UyarlanmisKagit[];
  ilerleme: { tamamlanan: number; toplam: number } | null;
  uretim: { saglayici: string; model: string };
}
export interface UyarlaYaniti {
  kagit_id: string;
  durum: "uyarlaniyor";
}
export interface OnayYaniti {
  id: string;
  durum: "onaylandi";
  onay_zamani: string;
}

export interface BaskiSorusu {
  soru_id: string;
  sira: number;
  etiket: string;
  degisti: boolean;
  /** `degisti` false ise null gelir; soru özgün görüntüsüyle basılır. */
  cumleler: string[] | null;
}
export interface Baski {
  kagit: { id: string; baslik: string; sinif: number };
  isaret: "□";
  isaret_no: number;
  ayarlar: Ayarlar;
  sorular: BaskiSorusu[];
}

// ---- 6 ve 12. İşaretler ve öneri ----
export type Sonuc = "dogru" | "yanlis" | "bos";
export interface OneriIstegi {
  isaretler: { soru_id: string; sonuc: Sonuc }[];
}
export interface OneriYaniti {
  uyarlanmis_kagit_id: string;
  isaretler: { soru_id: string; sonuc: Sonuc; en_uzun_cumle: number }[];
  oneri: { ayar: "max_kelime"; simdiki: MaxKelime; onerilen: MaxKelime; gerekce: string } | null;
  mesaj: string | null;
  durum: "ogretmen_onayi_bekliyor";
}
export interface KararYaniti {
  durum: "kabul_edildi" | "reddedildi";
  ayarlar: Ayarlar;
}

// ---- 13. Dışarı giden veri ----
export interface GidenVeri {
  toplam_bayt: number;
  kayitlar: {
    zaman: string;
    amac: "uyarlama" | "islem_cikarma" | "uyari";
    giden_metin: string;
    giden_bayt: number;
    model: string;
  }[];
}
