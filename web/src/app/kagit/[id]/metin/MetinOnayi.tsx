"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { ApiHatasi, gecici } from "@/api/hata";
import { apiAl } from "@/api/istemci";
import type { KagitSonucu, Ogrenci, Sayfa } from "@/api/tipler";
import { Anahtar } from "@/arayuz/Anahtar";
import { AltCubuk, EkranBasligi, GeriBaglantisi } from "@/arayuz/Ekran";
import { Iskelet } from "@/arayuz/Iskelet";
import { OgrenciSecimi } from "@/arayuz/OgrenciSecimi";
import { OzgunSayfa } from "@/arayuz/OzgunSayfa";
import { Simge } from "@/arayuz/Simge";
import { Dugme, Hata, SayiliAlan, hataMetni, soruAdi } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { karsilastirYolu } from "@/arayuz/yollar";

const YAKINLIK = { en_az: 100, en_cok: 200, adim: 25 };

export function MetinOnayi({ kagitId, ogrenciIdleri }: { kagitId: string; ogrenciIdleri: string[] }) {
  const { veri, hata, yenile } = useVeri((api) => Promise.all([api.kagit(kagitId), api.ogrenciler()]), kagitId);
  return (
    <main className="flex flex-1 flex-col">
      {veri && !hata ? <Form sonuc={veri[0]} ogrenciler={veri[1].ogrenciler} ilkSecim={ogrenciIdleri} /> : (
        <>
          <EkranBasligi ust="Adım 2 / 4" baslik="Okunan metin" />
          <div className="kap">
            {hata ? <Hata mesaj={hata} yeniden={() => void yenile()} /> : <Iskelet yazi="Okunan metin yükleniyor…" adet={4} kutu="h-24" />}
          </div>
        </>
      )}
    </main>
  );
}

function Form({ sonuc, ogrenciler, ilkSecim }: { sonuc: KagitSonucu; ogrenciler: Ogrenci[]; ilkSecim: string[] }) {
  const { kagit, sayfalar } = sonuc;
  const yonlendir = useRouter();
  const [sorular, setSorular] = useState(sonuc.sorular);
  const [secili, setSecili] = useState<string | null>(null);
  // İlk onaydan önce `atla` yalnızca güvenilir okunamayan soruda true gelir (docs/11, bölüm 10).
  const okunamayan = new Set(kagit.durum === "metin_onayi" ? sonuc.sorular.filter((s) => s.atla).map((s) => s.id) : []);
  const gecerli = (idler: string[]) => idler.filter((id) => ogrenciler.some((o) => o.id === id));
  // Öğrenciler yükleme ekranında seçildiyse bir daha sorulmaz.
  const [secimSor] = useState(gecerli(ilkSecim).length === 0);
  const [secim, setSecim] = useState(() => gecerli(secimSor ? sonuc.uyarlanmis_kagitlar.map((u) => u.ogrenci_id) : ilkSecim));
  const [hata, setHata] = useState<string | null>(null);
  const [tekrarlanabilir, setTekrarlanabilir] = useState(false);
  const [gidiyor, setGidiyor] = useState(false);

  const degistir = (id: string, yeni: { asil_metin?: string; atla?: boolean }) =>
    setSorular((eski) => eski.map((s) => (s.id === id ? { ...s, ...yeni } : s)));
  const soruyaGit = (id: string) => {
    setSecili(id);
    document.getElementById(`soru-${id}`)?.scrollIntoView({ block: "center" });
    document.getElementById(`metin-${id}`)?.focus({ preventScroll: true });
  };
  const uyarlanacak = sorular.filter((s) => !s.atla).length;

  const onayla = async () => {
    setTekrarlanabilir(false);
    if (sorular.some((s) => !s.asil_metin.trim())) return setHata("Metni boş bir soru var. Kâğıttaki metni yazın.");
    if (uyarlanacak === 0) return setHata("Bütün sorular \"değiştirme\" olarak işaretli. En az birinin işaretini kaldırın.");
    if (secim.length === 0) return setHata("En az bir öğrenci işaretleyin.");
    setHata(null);
    setGidiyor(true);
    try {
      const api = await apiAl();
      await api.sorulariOnayla(kagit.id, {
        sorular: sorular.map(({ id, asil_metin, atla }) => ({ id, asil_metin: asil_metin.trim(), atla })),
      });
      await api.uyarla(kagit.id, secim);
      yonlendir.push(karsilastirYolu(kagit.id));
    } catch (h) {
      if (h instanceof ApiHatasi && h.kod === "UYARLANIYOR") return yonlendir.push(karsilastirYolu(kagit.id));
      setHata(hataMetni(h));
      setTekrarlanabilir(gecici(h));
      setGidiyor(false);
    }
  };

  return (
    <>
      <EkranBasligi
        ust="Adım 2 / 4"
        ek={`${kagit.baslik} · ${kagit.sinif}. sınıf`}
        baslik="Okunan metin"
        aciklama="Metni kâğıtla karşılaştırın, gerekirse soru metinlerini düzenleyin."
        durum={`${sorular.length} soru bulundu, gerisi olduğu gibi kalacak`}
      />
      <div className={`kap grid gap-6 pb-8 ${sayfalar ? "lg:grid-cols-2 lg:items-start" : ""}`}>
        {sayfalar && <Onizleme sayfalar={sayfalar} sorular={sorular} secili={secili} sec={soruyaGit} />}
        <section aria-label="Okunan sorular" className={`flex min-w-0 flex-col gap-3.5 ${sayfalar ? "" : "max-w-3xl"}`}>
          <div className="flex min-h-[42px] items-center justify-between gap-4">
            <h2 className="text-[21px] font-bold">Soru metinleri</h2>
            <p className="text-[13px] font-medium text-ikincil">{sorular.length} soru</p>
          </div>
          <ol className="sirali flex flex-col gap-3.5">
            {sorular.map((s) => (
              <li key={s.id} id={`soru-${s.id}`} className="kart flex flex-col gap-[13px] p-[18px]" onFocus={() => setSecili(s.id)}>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-[9px]">
                    <span aria-hidden className={`grid size-[26px] place-items-center rounded-[7px] text-xs font-bold ${s.atla ? "bg-zemin text-ikincil" : "bg-birincil-zemin"}`}>{s.sira}</span>
                    <label htmlFor={`metin-${s.id}`} className="text-[15px] font-semibold">{soruAdi(s)}</label>
                  </div>
                  <button type="button" disabled={s.atla} onClick={() => document.getElementById(`metin-${s.id}`)?.focus()} className="flex min-h-8 cursor-pointer items-center gap-1.5 text-xs font-medium text-ikincil disabled:cursor-not-allowed">
                    <Simge ad="kalem-kucuk" />
                    Düzenle
                  </button>
                </div>
                <SayiliAlan id={`metin-${s.id}`} deger={s.asil_metin} kapali={s.atla} degistir={(asil_metin) => degistir(s.id, { asil_metin })} />
                {s.siklar && (
                  <p className="flex flex-wrap gap-x-6 text-[13px] text-ikincil">
                    <span className="sr-only">Şıklar, değişmez:</span>
                    {s.siklar.map((sik, i) => <span key={i}>{sik}</span>)}
                  </p>
                )}
                <Anahtar etiket="Bu soruyu değiştirme" acik={s.atla} degistir={(atla) => degistir(s.id, { atla })} yazili className="text-[13px]" />
                {s.atla && (
                  <p className="text-[13px] text-ikincil">
                    {okunamayan.has(s.id) && <><strong className="text-amber">! Güvenilir okunamadı.</strong> Değişsin isterseniz anahtarı kapatıp metni düzeltin. </>}
                    Kâğıtta özgün hâliyle kalacak, metni dışarıya gitmeyecek.
                  </p>
                )}
              </li>
            ))}
          </ol>

          {secimSor && <OgrenciSecimi ogrenciler={ogrenciler} secili={secim} degistir={setSecim} />}

          <div className="flex gap-3 rounded-[11px] bg-birincil-zemin p-3.5">
            <Simge ad="kilit-not" className="mt-0.5" />
            <div>
              <p className="text-sm font-semibold">Dışarıya yalnızca bu metin gidecek</p>
              <p className="text-xs text-ikincil">
                Onayladığınız {uyarlanacak} sorunun metni, varsa şıkları ve cümle uzunluğu sınırı gönderilir. Kâğıdın görseli ve öğrenci bilgileri gönderilmez.
              </p>
            </div>
          </div>
          {sonuc.uyarlanmis_kagitlar.length > 0 && (
            <p className="text-[13px]"><strong>Dikkat:</strong> Bu kâğıdın uyarlamaları var. Yeniden onaylarsanız silinir ve baştan üretilir.</p>
          )}
          {hata && <Hata mesaj={hata} yeniden={tekrarlanabilir ? () => void onayla() : undefined} />}
        </section>
      </div>
      <AltCubuk
        sol={<GeriBaglantisi href="/" />}
        orta="Yanlış okunan bir sayıyı sistem yakalayamaz."
        simge="belge"
        durum={`${sorular.length} soru${sayfalar ? ` · ${sayfalar.length} sayfa` : ""}`}
      >
        <Dugme onClick={() => void onayla()} mesgul={gidiyor && "Gönderiliyor…"}>Metni onayla</Dugme>
      </AltCubuk>
    </>
  );
}

/** Özgün sayfalar; soruya basınca sağdaki metnine gidilir. */
function Onizleme({ sayfalar, sorular, secili, sec }: {
  sayfalar: Sayfa[];
  sorular: { id: string; etiket: string; atla: boolean }[];
  secili: string | null;
  sec: (soruId: string) => void;
}) {
  const [yakinlik, setYakinlik] = useState(YAKINLIK.en_az);
  const dugme = (ad: string, simge: "eksi" | "arti-kucuk", yeni: number) => (
    <button type="button" aria-label={ad} disabled={yeni < YAKINLIK.en_az || yeni > YAKINLIK.en_cok} onClick={() => setYakinlik(yeni)} className="grid size-8 cursor-pointer place-items-center disabled:cursor-not-allowed disabled:opacity-40">
      <Simge ad={simge} />
    </button>
  );
  return (
    <section aria-label="Özgün kâğıt" className="kart flex min-w-0 flex-col overflow-hidden lg:sticky lg:top-4">
      <div className="flex min-h-[57px] items-center justify-between gap-4 border-b border-cizgi px-5">
        <h2 className="flex items-center gap-[9px] text-[15px] font-semibold"><Simge ad="belge" />Kâğıt önizlemesi</h2>
        <p className="text-xs font-medium text-ikincil">{sayfalar.length} sayfa</p>
      </div>
      <div className="flex flex-col items-center gap-4 bg-zemin px-[18px] py-[22px]">
        <div className="max-h-[70vh] w-full overflow-auto">
          <div className="mx-auto space-y-4" style={{ width: `${yakinlik}%`, maxWidth: `${(382 * yakinlik) / 100}px` }}>
            {sayfalar.map((s) => <OzgunSayfa key={s.no} sayfa={s} sorular={sorular} secili={secili} sec={sec} />)}
          </div>
        </div>
        <div className="flex items-center gap-1 rounded-lg border border-cizgi bg-yuzey px-1 text-[11px] font-semibold text-ikincil">
          {dugme("Uzaklaştır", "eksi", yakinlik - YAKINLIK.adim)}
          %{yakinlik}
          {dugme("Yakınlaştır", "arti-kucuk", yakinlik + YAKINLIK.adim)}
        </div>
      </div>
    </section>
  );
}
