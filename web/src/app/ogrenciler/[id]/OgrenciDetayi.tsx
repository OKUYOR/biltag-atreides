"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, useSyncExternalStore } from "react";
import { apiAl, type Api } from "@/api/istemci";
import type { AyarIstegi, Ogrenci } from "@/api/tipler";
import { BasiliTut } from "@/arayuz/BasiliTut";
import { AltCubuk, EkranBasligi, GeriBaglantisi } from "@/arayuz/Ekran";
import { OgrenciAlanlari, ogrenciOku } from "@/arayuz/OgrenciAlanlari";
import { dosyaIndir, pdfGoster } from "@/arayuz/dosyaIndir";
import { Simge } from "@/arayuz/Simge";
import { Dugme, Hata, Yukleniyor, dugmeSinifi, hataMetni } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { WordGorunumu } from "@/arayuz/WordGorunumu";
import { AyarFormu, OrnekKagit } from "./AyarFormu";

export function OgrenciDetayi({ ogrenciId }: { ogrenciId: string }) {
  const { veri, hata, yenile } = useVeri((api) => api.ogrenci(ogrenciId), ogrenciId);
  return (
    <main className="flex flex-1 flex-col">
      <EkranBasligi
        ust="Öğrenciler"
        baslik={veri?.ad ?? "Öğrenci"}
        aciklama="Ayarları değiştirdikçe sağdaki örnek kâğıt güncellenir."
        durum={veri && `${veri.sinif}. sınıf · Okuma desteği`}
      />
      {(hata || !veri) && (
        <div className="kap">
          {hata ? <Hata mesaj={hata} yeniden={() => void yenile()} /> : <Yukleniyor>Öğrenci yükleniyor…</Yukleniyor>}
        </div>
      )}
      {veri && <Icerik ogrenci={veri} yenile={yenile} />}
    </main>
  );
}

function Icerik({ ogrenci, yenile }: Bolum) {
  const { max_kelime, yazi_tipi, punto, satir_araligi, renkli_hece, opendyslexic, harf_araligi, kalin_sayilar, cumle_boslugu } = ogrenci.ayarlar;
  const [ayar, setAyar] = useState<AyarIstegi>({ max_kelime, yazi_tipi, punto, satir_araligi, renkli_hece, opendyslexic, harf_araligi, kalin_sayilar, cumle_boslugu });
  const kayit = useIslem();
  const silme = useIslem();
  const yonlendir = useRouter();
  const [belge, setBelge] = useState<AcikBelge | null>(null);
  // Kapanınca, başka belge açılınca veya sayfadan çıkınca bellekteki kopya bırakılır.
  useEffect(() => () => void (belge?.adres && URL.revokeObjectURL(belge.adres)), [belge]);
  const acik = belge && belge.yukleme === ogrenci.bep?.yukleme ? belge : null;
  const uyari = `${ogrenci.ad} silinsin mi? Ayarları, BEP belgesi ve uyarlanmış kâğıtları da silinir, geri alınamaz.`;
  return (
    <>
      <div className="kap grid items-start gap-6 pb-8 lg:grid-cols-[minmax(0,720fr)_minmax(0,552fr)]">
        <div className="flex min-w-0 flex-col gap-4">
          <div className="kart flex flex-col gap-4 p-[22px]">
            <h2 className="text-lg font-semibold">Okuma ayarları</h2>
            <BepBelgesi ogrenci={ogrenci} yenile={yenile} acik={!!acik} goster={setBelge} />
            <AyarFormu ayar={ayar} kayitli={ogrenci.ayarlar} degistir={(yeni) => { setAyar({ ...ayar, ...yeni }); kayit.temizle(); }} />
          </div>
          <Bilgiler ogrenci={ogrenci} yenile={yenile} />
          <p className="text-xs text-ikincil wrap-anywhere">
            Öğrenci silinince ayarları, BEP belgesi ve uyarlanmış kâğıtları da silinir, geri alınamaz.
          </p>
        </div>
        {acik ? <BelgePaneli belge={acik} kapat={() => setBelge(null)} /> : <OrnekKagit ayar={ayar} />}
      </div>
      <AltCubuk
        sol={<GeriBaglantisi href="/ogrenciler" />}
        className="max-md:static"
        ust={<div className="rounded-[11px] bg-zemin px-3 text-[13px]">{silme.sonuc}{kayit.sonuc}</div>}
      >
        <BasiliTut
          etiket="Öğrenciyi silmek için basılı tutun"
          uyari={uyari}
          kapali={silme.mesgul}
          onayla={() => void silme.yap((api) => api.ogrenciSil(ogrenci.id)).then((oldu) => void (oldu && yonlendir.replace("/ogrenciler")))}
        />
        <p className="flex items-center gap-2 text-[13px] font-medium text-ikincil max-sm:order-first max-sm:w-full max-sm:justify-center"><Simge ad="belge" />Ayarlar kâğıda uygulanır</p>
        <Dugme
          mesgul={kayit.mesgul && "Kaydediliyor…"}
          onClick={() => void kayit.yap((api) => api.ayarKaydet(ogrenci.id, ayar), "Ayarlar kaydedildi.").then((oldu) => void (oldu && yenile()))}
        >
          Kaydet
        </Dugme>
      </AltCubuk>
    </>
  );
}

interface Bolum {
  ogrenci: Ogrenci;
  yenile: () => Promise<void>;
}

/** Sunucu işlemini yürütür; bekleme, hata ve başarı iletisini tutar. */
function useIslem() {
  const [mesgul, setMesgul] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const [bitti, setBitti] = useState<string | null>(null);
  const yap = async (is: (api: Api) => Promise<unknown>, ileti: string | null = null) => {
    setHata(null);
    setBitti(null);
    setMesgul(true);
    try {
      await is(await apiAl());
      setBitti(ileti);
      return true;
    } catch (h) {
      setHata(hataMetni(h));
      return false;
    } finally {
      setMesgul(false);
    }
  };
  const sonuc = (
    <>
      <p role="status" className={bitti ? "mt-3" : ""}>{bitti && <><span className="text-yesil">✓</span> {bitti}</>}</p>
      {hata && <Hata mesaj={hata} />}
    </>
  );
  return { mesgul, yap, sonuc, uyar: setHata, temizle: () => setBitti(null) };
}

/** Açık BEP belgesi: PDF adresiyle, Word içeriğiyle. `yukleme`, belge değişince eskisi gösterilmesin diyedir. */
type AcikBelge = { ad: string; yukleme: string } & ({ adres: string; word?: never } | { adres?: never; word: Blob });

/** Geniş ekranda belge sayfanın yanında açılır; dar ekranda (telefon) PDF yeni sekmede daha iyi okunur. */
const GENIS = "(min-width: 1024px)";
const yanYana = () => !!window.matchMedia?.(GENIS).matches;

/** Pencere daraltılıp genişletilince Word belgesinin düğmesi de güncellenir. */
function useYanYana() {
  return useSyncExternalStore(
    (degisti) => {
      const sorgu = window.matchMedia?.(GENIS);
      sorgu?.addEventListener("change", degisti);
      return () => sorgu?.removeEventListener("change", degisti);
    },
    yanYana,
    () => false,
  );
}

const CERCEVE = "h-[calc(100vh-13rem)] min-h-[440px] w-full rounded-[8px] bg-white";

/** Örnek kâğıdın yerinde BEP belgesi. Tür sabitlenir: dosyanın içi başka olsa da sayfa olarak çalışmaz. */
function BelgePaneli({ belge, kapat }: { belge: AcikBelge; kapat: () => void }) {
  return (
    <figure className="flex min-w-0 flex-col gap-3 rounded-[15px] bg-bar p-4 lg:sticky lg:top-4">
      <figcaption className="flex flex-wrap items-center justify-between gap-3">
        <span className="min-w-0 text-[13px] font-semibold wrap-anywhere">BEP belgesi · {belge.ad}</span>
        <button type="button" onClick={kapat} className={dugmeSinifi("yan", "kucuk")}>Örnek kâğıda dön</button>
      </figcaption>
      {belge.word ? (
        <WordGorunumu key={belge.yukleme} belge={belge.word} baslik={`BEP belgesi: ${belge.ad}`} className={CERCEVE} />
      ) : (
        <iframe src={belge.adres} title={`BEP belgesi: ${belge.ad}`} className={CERCEVE} />
      )}
    </figure>
  );
}

const TARIH = new Intl.DateTimeFormat("tr-TR", { dateStyle: "long" });
const MB = 1024 * 1024;
const boyutYaz = (bayt: number) =>
  bayt < MB ? `${Math.max(1, Math.round(bayt / 1024))} KB` : `${(bayt / MB).toLocaleString("tr-TR", { maximumFractionDigits: 1 })} MB`;

const BAGLANTI = "min-h-11 cursor-pointer text-[13px] font-semibold hover:underline";

/** Belge yalnızca saklanır ve sahibine gösterilir; içeriği kodla okunmaz. */
function BepBelgesi({ ogrenci: { id, bep }, yenile, acik, goster }: Bolum & { acik: boolean; goster: (belge: AcikBelge | null) => void }) {
  const { mesgul, yap, sonuc } = useIslem();
  const genis = useYanYana();
  const word = !!bep && /\.docx$/i.test(bep.dosya_adi);
  return (
    <section aria-labelledby="bep-baslik" className="flex flex-col items-start gap-3">
      <h3 id="bep-baslik" className="text-[15px] font-semibold">BEP belgesi</h3>
      <p className="text-xs text-ikincil">İsteğe bağlı. Ayarları seçerken bakmanız için saklanır; ayarları kendiliğinden değiştirmez. Sistem belgeyi okumaz ve dışarıya göndermez.</p>
      <div className="flex flex-wrap items-center gap-3">
        {bep && (
          <>
            <p className="min-w-0 text-[13px] wrap-anywhere">
              <span>{bep.dosya_adi}</span> · {boyutYaz(bep.boyut)} · <span className="text-ikincil">{TARIH.format(new Date(bep.yukleme))}</span>
            </p>
            <span className="flex gap-3">
              {(/\.pdf$/i.test(bep.dosya_adi) || (word && genis)) && (
                <button
                  type="button"
                  disabled={mesgul}
                  onClick={() => {
                    if (yanYana()) {
                      if (acik) return goster(null);
                      return void yap(async (api) => {
                        if (word) return goster({ word: await api.bepIndir(id), ad: bep.dosya_adi, yukleme: bep.yukleme });
                        const blob = new Blob([await api.bepIndir(id)], { type: "application/pdf" });
                        goster({ adres: URL.createObjectURL(blob), ad: bep.dosya_adi, yukleme: bep.yukleme });
                      });
                    }
                    // Sekme tıklama anında açılır; istek bittikten sonra açılsaydı açılır pencere engellenirdi.
                    const sekme = window.open("", "_blank");
                    void yap(async (api) => {
                      if (!sekme) throw new Error("Yeni sekme açılamadı. Belgeyi indirerek açabilirsiniz.");
                      sekme.opener = null;
                      try {
                        pdfGoster(sekme, await api.bepIndir(id));
                      } catch (h) {
                        sekme.close();
                        throw h;
                      }
                    });
                  }}
                  className={BAGLANTI}
                >
                  {acik ? "Belgeyi kapat" : "Görüntüle"}
                </button>
              )}
              <button type="button" disabled={mesgul} onClick={() => void yap(async (api) => dosyaIndir(await api.bepIndir(id), bep.dosya_adi))} className={BAGLANTI}>İndir</button>
            </span>
          </>
        )}
        <label className={`${dugmeSinifi("yan", "kucuk")} has-focus-visible:outline-3 has-focus-visible:outline-offset-3 has-focus-visible:outline-birincil`}>
          {bep ? "Belgeyi değiştir" : "Belge ekle"}
          <input
            type="file"
            accept=".pdf,.docx"
            disabled={mesgul}
            className="sr-only"
            onChange={(o) => {
              const dosya = o.target.files?.[0];
              if (!dosya) return;
              void yap((api) => api.bepYukle(id, dosya), "Belge eklendi.").then((oldu) => void (oldu && yenile()));
              // Aynı dosya yeniden seçilince de olay gelsin.
              o.target.value = "";
            }}
          />
        </label>
        {bep && (
          <BasiliTut
            etiket="Belgeyi silmek için basılı tutun"
            uyari="Belge sunucudan silinir, geri alınamaz."
            kapali={mesgul}
            onayla={() => void yap((api) => api.bepSil(id), "Belge silindi.").then((oldu) => void (oldu && yenile()))}
          />
        )}
      </div>
      <div className="empty:hidden">{sonuc}</div>
      {bep && <p className="text-xs text-ikincil">Silinen belge geri alınamaz.</p>}
    </section>
  );
}

function Bilgiler({ ogrenci, yenile }: Bolum) {
  const { mesgul, yap, sonuc, uyar } = useIslem();
  return (
    <section aria-labelledby="bilgi-baslik" className="kart p-[22px]">
      <h2 id="bilgi-baslik" className="mb-4 text-lg font-semibold">Ad ve sınıf</h2>
      <form
        noValidate
        onSubmit={(olay) => {
          olay.preventDefault();
          const istek = ogrenciOku(olay.currentTarget);
          if (!istek) return uyar("Öğrencinin adını yazın ve sınıfını seçin.");
          void yap((api) => api.ogrenciDuzenle(ogrenci.id, istek), "Ad ve sınıf kaydedildi.").then((oldu) => void (oldu && yenile()));
        }}
      >
        <OgrenciAlanlari ad={ogrenci.ad} sinif={ogrenci.sinif} />
        {sonuc}
        <Dugme type="submit" tur="yan" disabled={mesgul} className="mt-4">Ad ve sınıfı kaydet</Dugme>
      </form>
    </section>
  );
}
