"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { apiAl, type Api } from "@/api/istemci";
import type { AyarIstegi, Ogrenci } from "@/api/tipler";
import { BasiliTut } from "@/arayuz/BasiliTut";
import { OgrenciAlanlari, ogrenciOku } from "@/arayuz/OgrenciAlanlari";
import { dosyaIndir } from "@/arayuz/dosyaIndir";
import { Dugme, Hata, Yukleniyor, dugmeSinifi, hataMetni } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { AyarFormu } from "./AyarFormu";

export function OgrenciDetayi({ ogrenciId }: { ogrenciId: string }) {
  const { veri, hata, yenile } = useVeri((api) => api.ogrenci(ogrenciId), ogrenciId);
  return (
    <main className="mx-auto max-w-4xl px-4 py-8">
      <Link href="/ogrenciler" className="text-birincil underline underline-offset-4">Bütün öğrenciler</Link>
      {hata && <Hata mesaj={hata} yeniden={() => void yenile()} />}
      {!veri && !hata && <Yukleniyor>Öğrenci yükleniyor…</Yukleniyor>}
      {veri && (
        <>
          <h1 className="mt-3 text-3xl font-bold wrap-anywhere">{veri.ad}</h1>
          <div className="mt-6 space-y-10">
            <Ayarlar ogrenci={veri} yenile={yenile} />
            <BepBelgesi ogrenci={veri} yenile={yenile} />
            <Bilgiler ogrenci={veri} yenile={yenile} />
            <Silme ogrenci={veri} />
          </div>
        </>
      )}
    </main>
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

function Ayarlar({ ogrenci, yenile }: Bolum) {
  const { max_kelime, yazi_tipi, punto, renkli_hece, opendyslexic } = ogrenci.ayarlar;
  const [ayar, setAyar] = useState<AyarIstegi>({ max_kelime, yazi_tipi, punto, renkli_hece, opendyslexic });
  const { mesgul, yap, sonuc, temizle } = useIslem();
  return (
    <section aria-labelledby="ayar-baslik">
      <h2 id="ayar-baslik" className="text-xl font-bold">Kâğıt ayarları</h2>
      <p className="mt-1 mb-4">BEP&apos;e bakarak seçin. Yeni ayar, bundan sonra uyarlanan kâğıtlarda kullanılır.</p>
      <AyarFormu ayar={ayar} kayitli={ogrenci.ayarlar} degistir={(yeni) => { setAyar({ ...ayar, ...yeni }); temizle(); }} />
      {sonuc}
      <Dugme
        mesgul={mesgul && "Kaydediliyor…"}
        className="mt-4 w-full sm:w-auto"
        onClick={() => void yap((api) => api.ayarKaydet(ogrenci.id, ayar), "Ayarlar kaydedildi.").then((oldu) => void (oldu && yenile()))}
      >
        Ayarları kaydet
      </Dugme>
    </section>
  );
}

const TARIH = new Intl.DateTimeFormat("tr-TR", { dateStyle: "long" });
const MB = 1024 * 1024;
const boyutYaz = (bayt: number) =>
  bayt < MB ? `${Math.max(1, Math.round(bayt / 1024))} KB` : `${(bayt / MB).toLocaleString("tr-TR", { maximumFractionDigits: 1 })} MB`;

/** Belge yalnızca saklanır ve geri verilir; içeriği açılmaz. */
function BepBelgesi({ ogrenci: { id, bep }, yenile }: Bolum) {
  const { mesgul, yap, sonuc } = useIslem();
  return (
    <section aria-labelledby="bep-baslik">
      <h2 id="bep-baslik" className="text-xl font-bold">BEP belgesi</h2>
      <p className="mt-1">İsteğe bağlı. Yalnızca saklanır, içeriği okunmaz ve dışarıya gönderilmez.</p>
      {bep && (
        <p className="mt-3 wrap-anywhere">
          <strong>{bep.dosya_adi}</strong> <span className="text-base text-ikincil">{boyutYaz(bep.boyut)}, {TARIH.format(new Date(bep.yukleme))}</span>
        </p>
      )}
      {sonuc}
      <div className="mt-3 flex flex-wrap gap-3">
        {bep && <Dugme tur="yan" disabled={mesgul} onClick={() => void yap(async (api) => dosyaIndir(await api.bepIndir(id), bep.dosya_adi))}>İndir</Dugme>}
        <label className={`${dugmeSinifi("yan")} cursor-pointer has-focus-visible:outline-3 has-focus-visible:outline-offset-3 has-focus-visible:outline-birincil`}>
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
            etiket="Belgeyi sil"
            uyari="Belge sunucudan silinir, geri alınamaz."
            kapali={mesgul}
            onayla={() => void yap((api) => api.bepSil(id), "Belge silindi.").then((oldu) => void (oldu && yenile()))}
          />
        )}
      </div>
      {bep && <p className="mt-2 text-base">Silinen belge geri alınamaz.</p>}
    </section>
  );
}

function Bilgiler({ ogrenci, yenile }: Bolum) {
  const { mesgul, yap, sonuc, uyar } = useIslem();
  return (
    <section aria-labelledby="bilgi-baslik">
      <h2 id="bilgi-baslik" className="mb-3 text-xl font-bold">Ad ve sınıf</h2>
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

function Silme({ ogrenci }: { ogrenci: Ogrenci }) {
  const yonlendir = useRouter();
  const { mesgul, yap, sonuc } = useIslem();
  const uyari = `${ogrenci.ad} silinsin mi? Ayarları, BEP belgesi ve uyarlanmış kâğıtları da silinir, geri alınamaz.`;
  return (
    <section aria-labelledby="sil-baslik" className="border-t border-cizgi pt-6">
      <h2 id="sil-baslik" className="text-xl font-bold">Öğrenciyi sil</h2>
      <p className="mt-1 mb-3 wrap-anywhere">Öğrencinin ayarları, BEP belgesi ve uyarlanmış kâğıtları da silinir, geri alınamaz.</p>
      {sonuc}
      <BasiliTut
        etiket="Öğrenciyi sil"
        uyari={uyari}
        kapali={mesgul}
        onayla={() => void yap((api) => api.ogrenciSil(ogrenci.id)).then((oldu) => void (oldu && yonlendir.replace("/ogrenciler")))}
      />
    </section>
  );
}
