"use client";

import Link from "next/link";
import { useState } from "react";
import { ApiHatasi, gecici } from "@/api/hata";
import { apiAl, type Api } from "@/api/istemci";
import type { KagitSonucu, KararYaniti, Ogrenci, OneriYaniti, Sonuc, UyarlanmisKagit } from "@/api/tipler";
import { ALAN, Dugme, Hata, SayiliMetin, Yukleniyor, hataMetni } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { ogrenciYolu, yazdirYolu } from "@/arayuz/yollar";

const SECENEKLER: [Sonuc, string][] = [["dogru", "Doğru"], ["yanlis", "Yanlış"], ["bos", "Boş"]];

export function Isaretle({ kagitId }: { kagitId: string }) {
  const { veri, hata, yenile } = useVeri((api) => Promise.all([api.kagit(kagitId), api.ogrenciler()]), kagitId);
  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="text-3xl font-bold wrap-anywhere">Soruları işaretle{veri && `: ${veri[0].kagit.baslik}`}</h1>
      <Link href={yazdirYolu(kagitId)} className="mt-2 inline-block text-birincil underline underline-offset-4">Yazdırma ekranına dön</Link>
      {hata && <Hata mesaj={hata} yeniden={() => void yenile()} />}
      {!veri && !hata && <Yukleniyor>Kâğıt yükleniyor…</Yukleniyor>}
      {veri && <Secim sonuc={veri[0]} ogrenciler={veri[1].ogrenciler} />}
    </main>
  );
}

/** Yalnızca onaylı kâğıtlar işaretlenir; basılıp çözülenler onlardır. */
function Secim({ sonuc, ogrenciler }: { sonuc: KagitSonucu; ogrenciler: Ogrenci[] }) {
  const hepsi = sonuc.uyarlanmis_kagitlar;
  const onayli = hepsi.filter((u) => u.durum === "onaylandi");
  const [secili, setSecili] = useState(onayli[0]?.id ?? "");
  const uk = onayli.find((u) => u.id === secili);
  const ad = (u: UyarlanmisKagit) => ogrenciler.find((o) => o.id === u.ogrenci_id)?.ad ?? "Öğrenci";

  if (!uk) return <p className="mt-6">Bu kâğıtta onaylanmış bir uyarlama yok. Önce karşılaştırma ekranında onaylayın.</p>;
  return (
    <>
      <p className="mt-4 max-w-prose">
        Çözülmüş kâğıda bakıp her soruyu işaretleyin. Kâğıdın fotoğrafı istenmez.
        İşaretler karardan sonra silinir, geçmiş tutulmaz.
      </p>
      <label className="mt-4 block max-w-sm font-bold">
        Kimin kâğıdı?
        <select value={uk.id} onChange={(o) => setSecili(o.target.value)} className={ALAN}>
          {hepsi.map((u) => (
            <option key={u.id} value={u.id} disabled={u.durum !== "onaylandi"}>
              {u.isaret} {u.isaret_no}: {ad(u)}{u.durum !== "onaylandi" && " (onaylanmadı)"}
            </option>
          ))}
        </select>
      </label>
      <Isaretler key={uk.id} sonuc={sonuc} uk={uk} />
    </>
  );
}

function Isaretler({ sonuc, uk }: { sonuc: KagitSonucu; uk: UyarlanmisKagit }) {
  const [isaretler, setIsaretler] = useState<Record<string, Sonuc>>({});
  const [oneri, setOneri] = useState<OneriYaniti | null>(null);
  const [karar, setKarar] = useState<KararYaniti | null>(null);
  const [hata, setHata] = useState<{ mesaj: string; yeniden?: () => void } | null>(null);
  const [mesgul, setMesgul] = useState(false);

  // Uyarlanmamış (değiştirilmeyen) sorular listelenmez: sunucu yalnızca bu kümeyi kabul eder.
  const sorular = sonuc.sorular.flatMap((asil) => {
    const yeni = uk.sorular.find((s) => s.soru_id === asil.id);
    return yeni ? [{ asil, cumleler: yeni.cumleler }] : [];
  });
  const eksik = sorular.filter(({ asil }) => !isaretler[asil.id]).length;

  const yap = async (is: (api: Api) => Promise<void>) => {
    setHata(null);
    setMesgul(true);
    try {
      await is(await apiAl());
    } catch (h) {
      // İşaretler sunucuda yoksa (sayfa eskimiş) öneri yeniden alınmalıdır.
      if (h instanceof ApiHatasi && h.kod === "ISARET_YOK") setOneri(null);
      setHata({ mesaj: hataMetni(h), yeniden: gecici(h) ? () => void yap(is) : undefined });
    } finally {
      setMesgul(false);
    }
  };
  const oneriAl = () => yap(async (api) => {
    setOneri(await api.oneriAl(uk.id, {
      isaretler: sorular.map(({ asil }) => ({ soru_id: asil.id, sonuc: isaretler[asil.id]! })),
    }));
  });
  const kararVer = (kabul: boolean) => yap(async (api) => setKarar(await api.oneriKarari(uk.id, kabul)));

  return (
    <>
      <ol className="mt-6 divide-y divide-cizgi border-y border-cizgi">
        {sorular.map(({ asil, cumleler }) => (
          <li key={asil.id} className="py-5">
            <fieldset disabled={mesgul || karar !== null}>
              <legend className="font-bold">{asil.etiket || `${asil.sira}.`} soru</legend>
              <ul className="mt-1 text-xl leading-relaxed">
                {cumleler.map((c, i) => <li key={i}><SayiliMetin metin={c} /></li>)}
              </ul>
              <div className="mt-3 flex flex-wrap gap-x-8 gap-y-2">
                {SECENEKLER.map(([deger, ad]) => (
                  <label key={deger} className="flex cursor-pointer items-center gap-3">
                    <input
                      type="radio"
                      name={`${uk.id}-${asil.id}`}
                      className="size-5 accent-birincil"
                      checked={isaretler[asil.id] === deger}
                      onChange={() => {
                        setIsaretler({ ...isaretler, [asil.id]: deger });
                        // İşaret değişince eski öneri geçersizdir.
                        setOneri(null);
                        setHata(null);
                      }}
                    />
                    {ad}
                  </label>
                ))}
              </div>
            </fieldset>
          </li>
        ))}
      </ol>

      {hata && <Hata {...hata} />}

      {!oneri && !karar && (
        <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-2">
          <Dugme onClick={() => void oneriAl()} disabled={eksik > 0 || mesgul}>{mesgul ? "Bakılıyor…" : "Öneri al"}</Dugme>
          {eksik > 0 && <p>İşaretlenmemiş {eksik} soru var.</p>}
        </div>
      )}

      {oneri && !karar && (
        <section aria-label="Öneri" role="status" className="mt-6 border-l-8 border-birincil border border-cizgi bg-yuzey p-5">
          {oneri.oneri ? (
            <>
              <h2 className="font-bold">Öneri: bir cümle en fazla {oneri.oneri.onerilen} kelime olsun</h2>
              <p className="mt-1">Şimdiki ayar {oneri.oneri.simdiki} kelime. {oneri.oneri.gerekce}</p>
              <p className="mt-1">Kabul etmeden hiçbir ayar değişmez.</p>
              <div className="mt-4 flex flex-wrap gap-3">
                <Dugme onClick={() => void kararVer(true)} disabled={mesgul}>Kabul et</Dugme>
                <Dugme tur="yan" onClick={() => void kararVer(false)} disabled={mesgul}>Reddet</Dugme>
              </div>
            </>
          ) : (
            <>
              <p>{oneri.mesaj}</p>
              <Dugme onClick={() => void kararVer(false)} disabled={mesgul} className="mt-4">Tamam, işaretleri sil</Dugme>
            </>
          )}
        </section>
      )}

      {karar && (
        <section aria-label="Karar" role="status" className="mt-6 border-l-8 border-yesil border border-cizgi bg-yuzey p-5">
          {karar.durum === "kabul_edildi" ? (
            <p>
              <span className="text-yesil">✓</span> Ayar değişti: bir cümle en fazla <strong>{karar.ayarlar.max_kelime}</strong> kelime.
              Bundan sonra uyarlanan kâğıtlarda kullanılır.
            </p>
          ) : (
            <p><span className="text-yesil">✓</span> Ayar değişmedi.</p>
          )}
          <p className="mt-1">İşaretler silindi.</p>
          <Link href={ogrenciYolu(uk.ogrenci_id)} className="mt-3 inline-block text-birincil underline underline-offset-4">Öğrencinin ayarlarına bak</Link>
        </section>
      )}
    </>
  );
}
