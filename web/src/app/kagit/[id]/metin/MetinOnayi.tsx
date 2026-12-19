"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { ApiHatasi, gecici } from "@/api/hata";
import { apiAl } from "@/api/istemci";
import type { KagitSonucu, Ogrenci } from "@/api/tipler";
import { OgrenciSecimi } from "@/arayuz/OgrenciSecimi";
import { OzgunSayfa } from "@/arayuz/OzgunSayfa";
import { Iskelet } from "@/arayuz/Iskelet";
import { Adimlar, Dugme, Hata, SayiliAlan, hataMetni } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { karsilastirYolu } from "@/arayuz/yollar";

export function MetinOnayi({ kagitId, ogrenciIdleri }: { kagitId: string; ogrenciIdleri: string[] }) {
  const { veri, hata, yenile } = useVeri((api) => Promise.all([api.kagit(kagitId), api.ogrenciler()]), kagitId);
  return (
    <main className="mx-auto max-w-7xl px-4 py-6">
      <Adimlar simdiki={2} />
      {hata ? <Hata mesaj={hata} yeniden={() => void yenile()} />
        : !veri ? <Iskelet yazi="Okunan metin yükleniyor…" adet={4} kutu="h-24" />
        : <Form sonuc={veri[0]} ogrenciler={veri[1].ogrenciler} ilkSecim={ogrenciIdleri} />}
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
      <h1 className="mt-6 text-3xl font-bold wrap-anywhere">{kagit.baslik}</h1>
      <p className="mt-2 max-w-prose">
        {sorular.length} soru bulundu, gerisi olduğu gibi kalacak. Sayıları kâğıtla karşılaştırın:
        yanlış okunan bir sayıyı sistem yakalayamaz.
      </p>
      <div className={`mt-6 grid gap-8 ${sayfalar ? "lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]" : "max-w-3xl"}`}>
        {sayfalar && (
          <section aria-label="Özgün kâğıt" className="space-y-4 lg:sticky lg:top-4 lg:max-h-[calc(100vh-2rem)] lg:self-start lg:overflow-y-auto">
            {sayfalar.map((s) => <OzgunSayfa key={s.no} sayfa={s} sorular={sorular} secili={secili} sec={soruyaGit} />)}
          </section>
        )}
        <section aria-label="Okunan sorular" className="min-w-0">
          <ol className="divide-y divide-cizgi border-y border-cizgi">
            {sorular.map((s) => (
              <li key={s.id} id={`soru-${s.id}`} className="py-5" onFocus={() => setSecili(s.id)}>
                <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
                  <label htmlFor={`metin-${s.id}`} className="font-bold">{s.etiket || `${s.sira}.`} soru</label>
                  <label className="flex cursor-pointer items-center gap-3 text-base">
                    <input
                      type="checkbox"
                      checked={s.atla}
                      onChange={(o) => degistir(s.id, { atla: o.target.checked })}
                      className="size-5 accent-birincil"
                    />
                    Bu soruyu değiştirme
                  </label>
                </div>
                <div className="mt-2">
                  <SayiliAlan id={`metin-${s.id}`} deger={s.asil_metin} kapali={s.atla} degistir={(asil_metin) => degistir(s.id, { asil_metin })} />
                </div>
                {s.siklar && (
                  <p className="mt-2 flex flex-wrap gap-x-6 text-ikincil">
                    <span className="sr-only">Şıklar, değişmez:</span>
                    {s.siklar.map((sik, i) => <span key={i}>{sik}</span>)}
                  </p>
                )}
                {s.atla && (
                  <p className="mt-2 text-base">
                    {okunamayan.has(s.id) && <><strong>! Güvenilir okunamadı.</strong> Değişsin isterseniz işareti kaldırıp metni düzeltin. </>}
                    Kâğıtta özgün hâliyle kalacak, metni dışarıya gitmeyecek.
                  </p>
                )}
              </li>
            ))}
          </ol>

          {secimSor && <div className="mt-8"><OgrenciSecimi ogrenciler={ogrenciler} secili={secim} degistir={setSecim} /></div>}

          <div className="mt-8 border border-cizgi bg-yuzey p-5">
            <p className="font-bold">Dışarıya yalnızca bu metin gidecek.</p>
            <p className="mt-1">
              Onayladığınız {uyarlanacak} sorunun metni, varsa şıkları ve cümle uzunluğu sınırı gönderilir.
              Öğrencinin adı, sınıfı, BEP belgesi ve kâğıdın fotoğrafı gönderilmez.
            </p>
            {sonuc.uyarlanmis_kagitlar.length > 0 && (
              <p className="mt-3"><strong>Dikkat:</strong> Bu kâğıdın uyarlamaları var. Yeniden onaylarsanız silinir ve baştan üretilir.</p>
            )}
            {hata && <Hata mesaj={hata} yeniden={tekrarlanabilir ? () => void onayla() : undefined} />}
            <Dugme onClick={() => void onayla()} mesgul={gidiyor && "Gönderiliyor…"} className="mt-4 w-full sm:w-auto">
              Metni onayla ve uyarla
            </Dugme>
          </div>
        </section>
      </div>
    </>
  );
}
