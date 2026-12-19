// Arayüzün sunucuyla konuştuğu tek dosya.
import { ApiHatasi, hatayaCevir } from "./hata";
import type {
  AyarIstegi, Baski, BepBelgesi, GidenVeri, GirisIstegi, KagitListesi, KagitSonucu, KararYaniti, KayitIstegi,
  Ogrenci, OgrenciIstegi, OgrenciListesi, Ogretmen, OkunanKagit, OnayYaniti, OneriIstegi, OneriYaniti,
  SoruOnayIstegi, UyarlaYaniti, UyarlanmisSoru,
} from "./tipler";

export interface Api {
  kayit(istek: KayitIstegi): Promise<Ogretmen>;
  giris(istek: GirisIstegi): Promise<Ogretmen>;
  cikis(): Promise<void>;
  ben(): Promise<Ogretmen>;

  ogrenciler(): Promise<OgrenciListesi>;
  ogrenciEkle(istek: OgrenciIstegi): Promise<Ogrenci>;
  ogrenci(id: string): Promise<Ogrenci>;
  ogrenciDuzenle(id: string, istek: Partial<OgrenciIstegi>): Promise<Ogrenci>;
  ogrenciSil(id: string): Promise<void>;
  ayarKaydet(id: string, istek: AyarIstegi): Promise<Ogrenci>;
  bepYukle(id: string, dosya: File): Promise<BepBelgesi>;
  bepIndir(id: string): Promise<Blob>;
  bepSil(id: string): Promise<void>;

  kagitlar(): Promise<KagitListesi>;
  kagitYukle(istek: { dosya: File; baslik: string; sinif: number }): Promise<OkunanKagit>;
  sorulariOnayla(id: string, istek: SoruOnayIstegi): Promise<OkunanKagit>;
  kagit(id: string): Promise<KagitSonucu>;
  /** `gorsel`: sayfanın sözleşmedeki `/api/v1/...` yolu. */
  sayfaGorseli(gorsel: string): Promise<Blob>;

  uyarla(id: string, ogrenciIdleri: string[]): Promise<UyarlaYaniti>;
  soruDuzelt(id: string, istek: { cumleler: string[] }): Promise<UyarlanmisSoru>;
  soruYenidenUret(id: string): Promise<UyarlanmisSoru>;
  soruAsliKullan(id: string): Promise<UyarlanmisSoru>;
  onayla(id: string): Promise<OnayYaniti>;
  baski(id: string): Promise<Baski>;
  word(id: string): Promise<Blob>;

  oneriAl(id: string, istek: OneriIstegi): Promise<OneriYaniti>;
  oneriKarari(id: string, kabul: boolean): Promise<KararYaniti>;

  gidenVeri(): Promise<GidenVeri>;
}

const KOK = "/api/v1";
export const OTURUM_BITTI = "oturum-bitti";

async function iste(yontem: string, adres: string, govde?: unknown): Promise<Response> {
  const form = govde instanceof FormData;
  let yanit: Response;
  try {
    yanit = await fetch(adres, {
      method: yontem,
      headers: govde === undefined || form ? undefined : { "content-type": "application/json" },
      body: govde === undefined ? undefined : form ? govde : JSON.stringify(govde),
    });
  } catch {
    throw new ApiHatasi(0, "BAGLANTI_YOK", "Sunucuya ulaşılamadı. Bağlantınızı kontrol edip yeniden deneyin.");
  }
  if (!yanit.ok) {
    const hata = await hatayaCevir(yanit);
    // Oturum 12 saatte biter; Cerceve bunu duyunca giriş ekranını açar.
    if (hata.kod === "GIRIS_GEREKLI" && typeof window !== "undefined") window.dispatchEvent(new Event(OTURUM_BITTI));
    throw hata;
  }
  return yanit;
}

const json = async <T>(yontem: string, yol: string, govde?: unknown) =>
  (await (await iste(yontem, KOK + yol, govde)).json()) as T;
const bos = async (yontem: string, yol: string) => void (await iste(yontem, KOK + yol));
const dosya = async (adres: string) => (await iste("GET", adres)).blob();
const form = (alanlar: Record<string, string | File>) => {
  const f = new FormData();
  for (const [ad, deger] of Object.entries(alanlar)) f.set(ad, deger);
  return f;
};
const k = encodeURIComponent;

export const gercekApi: Api = {
  kayit: (istek) => json("POST", "/hesap/kayit", istek),
  giris: (istek) => json("POST", "/hesap/giris", istek),
  cikis: () => bos("POST", "/hesap/cikis"),
  ben: () => json("GET", "/hesap/ben"),

  ogrenciler: () => json("GET", "/ogrenciler"),
  ogrenciEkle: (istek) => json("POST", "/ogrenciler", istek),
  ogrenci: (id) => json("GET", `/ogrenciler/${k(id)}`),
  ogrenciDuzenle: (id, istek) => json("PATCH", `/ogrenciler/${k(id)}`, istek),
  ogrenciSil: (id) => bos("DELETE", `/ogrenciler/${k(id)}`),
  ayarKaydet: (id, istek) => json("PUT", `/ogrenciler/${k(id)}/ayarlar`, istek),
  bepYukle: (id, d) => json("POST", `/ogrenciler/${k(id)}/bep`, form({ dosya: d })),
  bepIndir: (id) => dosya(`${KOK}/ogrenciler/${k(id)}/bep`),
  bepSil: (id) => bos("DELETE", `/ogrenciler/${k(id)}/bep`),

  kagitlar: () => json("GET", "/kagitlar"),
  kagitYukle: ({ dosya: d, baslik, sinif }) => json("POST", "/kagitlar", form({ dosya: d, baslik, sinif: String(sinif) })),
  sorulariOnayla: (id, istek) => json("PUT", `/kagitlar/${k(id)}/sorular`, istek),
  kagit: (id) => json("GET", `/kagitlar/${k(id)}`),
  sayfaGorseli: (gorsel) => dosya(gorsel),

  uyarla: (id, ogrenci_idleri) => json("POST", `/kagitlar/${k(id)}/uyarla`, { ogrenci_idleri }),
  soruDuzelt: (id, istek) => json("PATCH", `/uyarlanmis-sorular/${k(id)}`, istek),
  soruYenidenUret: (id) => json("POST", `/uyarlanmis-sorular/${k(id)}/yeniden-uret`),
  soruAsliKullan: (id) => json("POST", `/uyarlanmis-sorular/${k(id)}/asli-kullan`),
  onayla: (id) => json("POST", `/uyarlanmis-kagitlar/${k(id)}/onay`),
  baski: (id) => json("GET", `/uyarlanmis-kagitlar/${k(id)}/baski`),
  word: (id) => dosya(`${KOK}/uyarlanmis-kagitlar/${k(id)}/word`),

  oneriAl: (id, istek) => json("POST", `/uyarlanmis-kagitlar/${k(id)}/cozum/oneri`, istek),
  oneriKarari: (id, kabul) => json("POST", `/uyarlanmis-kagitlar/${k(id)}/cozum/oneri/karar`, { kabul }),

  gidenVeri: () => json("GET", "/giden-veri"),
};

/** Derleme anında seçilir: `NEXT_PUBLIC_SAHTE_VERI=1` ise sahte veri. */
export async function apiAl(): Promise<Api> {
  if (process.env.NEXT_PUBLIC_SAHTE_VERI === "1") return (await import("./sahte/sunucu")).sahteApi;
  return gercekApi;
}
