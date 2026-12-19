"use client";

import Link from "next/link";
import { useState, type ReactNode } from "react";
import { ApiHatasi } from "@/api/hata";
import { apiAl } from "@/api/istemci";
import type { KagitSonucu, Kaynak, Ogrenci, Sayfa, UyarlanmisKagit } from "@/api/tipler";
import { AltCubuk, EkranBasligi, GeriBaglantisi } from "@/arayuz/Ekran";
import { KagitOnizleme } from "@/arayuz/KagitOnizleme";
import { Segment } from "@/arayuz/Segment";
import { Simge } from "@/arayuz/Simge";
import type { HazirKagit } from "@/kagit/hazirla";
import { OzgunSayfa } from "@/arayuz/OzgunSayfa";
import { dosyaIndir } from "@/arayuz/dosyaIndir";
import { Dugme, Hata, KayittanNotu, Yukleniyor, dugmeSinifi, hataMetni, useTamam } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { isaretleYolu, karsilastirYolu } from "@/arayuz/yollar";
import { farkliGorunur } from "@/kagit/yaziTipi";

const ZAMAN = new Intl.DateTimeFormat("tr-TR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
const silinmisMi = (h: unknown) => h instanceof ApiHatasi && h.kod === "OZGUN_SILINDI";
const YAN_YANA = "Özgün ve uyarlanmış kâğıdı yan yana inceleyin, ardından PDF'yi indirin.";
const UST_USTE = "Çizgiyi sürükleyerek iki kâğıdı karşılaştırın, ardından PDF'yi indirin.";
const BAGLANTI = "font-semibold underline underline-offset-4";

export function Yazdir({ kagitId }: { kagitId: string }) {
  const { veri, hata, yenile } = useVeri((api) => Promise.all([api.kagit(kagitId), api.ogrenciler()]), kagitId);
  return (
    <main className="flex flex-1 flex-col">
      {veri && <Kagit sonuc={veri[0]} ogrenciler={veri[1].ogrenciler} hata={hata && <Hata mesaj={hata} yeniden={() => void yenile()} />} />}
      {!veri && (
        <>
          <EkranBasligi ust="Adım 4 / 4" baslik="Yazdır" />
          <div className="kap">{hata ? <Hata mesaj={hata} yeniden={() => void yenile()} /> : <Yukleniyor>Kâğıt yükleniyor…</Yukleniyor>}</div>
        </>
      )}
    </main>
  );
}

function Kagit({ sonuc, ogrenciler, hata }: { sonuc: KagitSonucu; ogrenciler: Ogrenci[]; hata: ReactNode }) {
  const { kagit, sayfalar, uyarlanmis_kagitlar: hepsi } = sonuc;
  const onayli = hepsi.filter((u) => u.durum === "onaylandi");
  const [secili, setSecili] = useState(() => onayli.map((u) => u.id));
  const [ustUste, setUstUste] = useState(false);
  const word = kagit.kaynak === "docx";
  // Word kâğıdında sayfa hiç gelmez; fotoğraf ve PDF'te gelmiyorsa 24 saat dolmuştur.
  const [silindi, setSilindi] = useState(!word && !sayfalar);
  const ad = (u: UyarlanmisKagit) => ogrenciler.find((o) => o.id === u.ogrenci_id)?.ad ?? "Öğrenci";
  const secilenler = onayli.filter((u) => secili.includes(u.id));
  const ilkSayfa = sayfalar?.[0];
  const a4 = ilkSayfa && Math.round(ilkSayfa.genislik_mm) === 210 && Math.round(ilkSayfa.yukseklik_mm) === 297;

  const geri = <GeriBaglantisi href={karsilastirYolu(kagit.id)} />;
  const silinme = kagit.ozgun_silinme && !silindi && (
    <p>Özgün dosya sunucudan silinecek: <strong>{ZAMAN.format(new Date(kagit.ozgun_silinme))}</strong>. O zamana kadar indirin.</p>
  );
  const isaretle = onayli.length > 0 && (
    <p className="text-[13px]">
      Kâğıt çözüldü mü? <Link href={isaretleYolu(kagit.id)} className={BAGLANTI}>Soruları işaretleyip ayar önerisi alın</Link>
    </p>
  );
  const pdf = !silindi && !!sayfalar && secilenler.length > 0;

  return (
    <>
      <EkranBasligi
        ust="Adım 4 / 4"
        ek={`${kagit.baslik} · ${kagit.sinif}. sınıf`}
        baslik="Yazdır"
        aciklama={word ? "Uyarlanmış Word dosyasını indirip yazdırın." : ustUste ? UST_USTE : YAN_YANA}
        durum={!silindi && secilenler.length > 0 && "Yazdırmaya hazır"}
      />
      <div className="kap flex flex-col gap-3.5 pb-8">
        {hata}
        <KayittanNotu saglayici={sonuc.uretim.saglayici} />
        {hepsi.length === 0 && <p>Bu kâğıt henüz hiçbir öğrenci için uyarlanmadı.</p>}
        {silindi && (
          <div role="alert" className="max-w-2xl rounded-[11px] border border-kirmizi bg-kirmizi-kutu px-4 py-3">
            <p><strong>Özgün dosya silindi.</strong> Dosyalar en çok 24 saat saklanır. Kâğıdı yeniden yükleyin.</p>
            <Link href="/yeni" className={`${dugmeSinifi()} mt-3`}>Kâğıdı yeniden yükle</Link>
          </div>
        )}
        {!silindi && hepsi.length > 0 && (
          <>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <fieldset className="max-w-full">
                <legend className="sr-only">Kimin kâğıdı?</legend>
                <div className="flex flex-wrap gap-[3px] rounded-[11px] bg-bar p-1">
                  {hepsi.map((u) => {
                    const acik = secili.includes(u.id);
                    return (
                      <label key={u.id} className={`flex min-h-9 max-w-full cursor-pointer items-center gap-[7px] rounded-[9px] border px-4 text-[13px] has-disabled:cursor-not-allowed has-focus-visible:outline-3 has-focus-visible:outline-birincil ${acik ? "border-cizgi bg-yuzey font-semibold" : "border-transparent font-medium text-ikincil"}`}>
                        <input
                          type="checkbox"
                          className="sr-only"
                          disabled={u.durum !== "onaylandi"}
                          checked={acik}
                          onChange={(o) => setSecili(o.target.checked ? [...secili, u.id] : secili.filter((id) => id !== u.id))}
                        />
                        <Simge ad={acik ? "tik-sekme" : "kisi"} />
                        <span className="min-w-0 wrap-anywhere">{u.isaret} {u.isaret_no}: {ad(u)}</span>
                      </label>
                    );
                  })}
                </div>
              </fieldset>
              {!word && (
                <div className="flex flex-wrap items-center gap-4">
                  <Segment soru="Karşılaştırma görünümü" gizliSoru deger={ustUste} secenekler={[[false, "Yan yana"], [true, "Üst üste"]]} sec={setUstUste} />
                  {ilkSayfa && (
                    <p className="flex items-center gap-2 text-[13px] font-medium text-ikincil">
                      <Simge ad="sayfa" />
                      {a4 ? "A4 · Dikey" : `${Math.round(ilkSayfa.genislik_mm)} × ${Math.round(ilkSayfa.yukseklik_mm)} mm`}
                    </p>
                  )}
                </div>
              )}
            </div>
            <p className="text-xs text-ikincil">Kâğıtta öğrenci adı yoktur, alt köşede yalnızca □ ve numarası vardır. Kime ait olduğu yalnızca burada yazar.</p>
            {hepsi.filter((u) => u.durum !== "onaylandi").map((u) => (
              <p key={u.id} className="text-[13px]">✗ {u.isaret} {u.isaret_no}: {ad(u)} onaylanmadı, <Link href={karsilastirYolu(kagit.id)} className={BAGLANTI}>önce onaylayın</Link></p>
            ))}
            {secilenler.length === 0 && <p>Önizleme ve indirme için onaylanmış bir kâğıt işaretleyin.</p>}
          </>
        )}
        {!pdf && !(word && !silindi && secilenler.length > 0) && isaretle}
      </div>

      {pdf ? (
        <PdfGorunumu kagitId={kagit.id} kaynak={kagit.kaynak} sayfalar={sayfalar} onayli={onayli} secilenler={secilenler} ad={ad} silindi={() => setSilindi(true)} ustUste={ustUste} a4={!!a4} geri={geri} silinme={silinme} isaretle={isaretle} />
      ) : word && !silindi && secilenler.length > 0 ? (
        <WordIndir kagitlar={secilenler} silindi={() => setSilindi(true)} geri={geri} silinme={silinme} isaretle={isaretle} />
      ) : (
        <AltCubuk sol={geri} orta={silinme} />
      )}
    </>
  );
}

type AltOzelligi = { geri: ReactNode; silinme: ReactNode; isaretle: ReactNode };

function WordIndir({ kagitlar, silindi, geri, silinme, isaretle }: { kagitlar: UyarlanmisKagit[]; silindi: () => void } & AltOzelligi) {
  const [hata, setHata] = useState<string | null>(null);
  const [inen, setInen] = useState<string | null>(null);
  const indir = async (u: UyarlanmisKagit) => {
    setHata(null);
    setInen(u.id);
    try {
      dosyaIndir(await (await apiAl()).word(u.id), `kagit-${u.isaret_no}.docx`);
    } catch (h) {
      if (silinmisMi(h)) silindi();
      else setHata(hataMetni(h));
    } finally {
      setInen(null);
    }
  };
  return (
    <>
      <section aria-label="Word dosyaları" className="kap flex flex-col gap-3.5 pb-8">
        <div className="kart flex items-center gap-3 p-[22px]">
          <Simge ad="belge" />
          <p>Kâğıt Word dosyasından geldi; çıktısı da Word dosyasıdır ve önizlemesi gösterilmez.</p>
        </div>
        {hata && <Hata mesaj={hata} />}
        {isaretle}
      </section>
      <AltCubuk sol={geri} orta={silinme}>
        {kagitlar.map((u) => (
          <Dugme key={u.id} disabled={inen !== null} mesgul={inen === u.id && "Hazırlanıyor…"} onClick={() => void indir(u)}>
            {`${u.isaret} ${u.isaret_no} için .docx indir`}
          </Dugme>
        ))}
      </AltCubuk>
    </>
  );
}

function PdfGorunumu({ kagitId, kaynak, sayfalar, onayli, secilenler, ad, silindi, ustUste, a4, geri, silinme, isaretle }: {
  kagitId: string;
  kaynak: Kaynak;
  sayfalar: Sayfa[];
  /** Seçim değişince yeniden hazırlanmasın diye onaylıların hepsi baştan hazırlanır. */
  onayli: UyarlanmisKagit[];
  secilenler: UyarlanmisKagit[];
  ad: (u: UyarlanmisKagit) => string;
  silindi: () => void;
  ustUste: boolean;
  a4: boolean;
} & AltOzelligi) {
  const { veri: hazir, hata, yenile } = useVeri(async (api) => {
    try {
      // react-pdf yalnızca gerektiğinde ve yalnızca tarayıcıda yüklenir.
      const { kagitlariHazirla } = await import("@/kagit/indir");
      return await kagitlariHazirla(api, { kaynak, sayfalar, idler: onayli.map((u) => u.id) });
    } catch (h) {
      if (silinmisMi(h)) silindi();
      throw h;
    }
  }, kagitId);
  const [iniyor, setIniyor] = useState(false);
  const [indi, setIndi] = useTamam();
  const [inmeHatasi, setInmeHatasi] = useState<string | null>(null);

  const secilenHazir = hazir?.filter((h) => secilenler.some((u) => u.id === h.id)) ?? [];
  const sayfaSayisi = secilenHazir.reduce((toplam, h) => toplam + h.sayfalar.length, 0);
  const indir = async () => {
    setInmeHatasi(null);
    setIniyor(true);
    try {
      const { pdfYap } = await import("@/kagit/indir");
      const { blob, ad: dosyaAdi } = await pdfYap(secilenHazir);
      dosyaIndir(blob, dosyaAdi);
      setIndi(true);
    } catch (h) {
      setInmeHatasi(hataMetni(h));
    } finally {
      setIniyor(false);
    }
  };

  return (
    <>
      <div className="kap flex flex-col gap-6 pb-8">
        {hata && <Hata mesaj={hata} yeniden={() => void yenile()} />}
        {!hata && !hazir && <Yukleniyor>Önizleme hazırlanıyor…</Yukleniyor>}
        {hazir && secilenler.map((u) => {
          const onizleme = hazir.find((h) => h.id === u.id);
          return onizleme && (
            <section key={u.id} aria-labelledby={`onizleme-${u.id}`} className="flex flex-col gap-3">
              <h2 id={`onizleme-${u.id}`} className={secilenler.length > 1 ? "text-[17px] font-semibold wrap-anywhere" : "sr-only"}>{u.isaret} {u.isaret_no}: {ad(u)}</h2>
              {farkliGorunur(u.ayarlar) && (
                <p className="rounded-[11px] border border-amber px-4 py-2.5 text-[13px]"><strong>! Uyarı:</strong> Bu kâğıt sınıfınkinden farklı görünecek.</p>
              )}
              {ustUste ? <Kaydirici sayfalar={sayfalar} kagit={onizleme} /> : (
                <div className="sirali grid items-start gap-[18px] md:grid-cols-2">
                  <Kart baslik="Özgün kâğıt" yan="Kaynak belge">
                    {sayfalar.map((s, i) => <SayfaKutusu key={s.no} no={i + 1} toplam={sayfalar.length}><OzgunSayfa sayfa={s} /></SayfaKutusu>)}
                  </Kart>
                  <Kart baslik="Uyarlanmış kâğıt" yan={ad(u)}>
                    {onizleme.sayfalar.map((_, i) => <SayfaKutusu key={i} no={i + 1} toplam={onizleme.sayfalar.length}><KagitOnizleme kagit={onizleme} yalniz={i} /></SayfaKutusu>)}
                  </Kart>
                </div>
              )}
            </section>
          );
        })}
        <p className="text-[13px] text-ikincil">Yazdırırken ölçeği %100 (gerçek boyut) seçin.</p>
        {isaretle}
      </div>
      <AltCubuk sol={geri} orta={silinme}>
        {inmeHatasi && <div className="order-first w-full"><Hata mesaj={inmeHatasi} /></div>}
        {sayfaSayisi > 0 && (
          <p className="flex items-center gap-2 text-[13px] font-medium text-ikincil"><Simge ad="yazici" />{a4 && "A4 · "}{sayfaSayisi} sayfa</p>
        )}
        {hazir && (
          <Dugme onClick={() => void indir()} mesgul={iniyor && "Hazırlanıyor…"} tamam={indi}>
            {secilenHazir.length > 1 ? `${secilenHazir.length} kâğıdı tek PDF olarak indir` : "PDF indir"}
          </Dugme>
        )}
      </AltCubuk>
    </>
  );
}

function Kart({ baslik, yan, children }: { baslik: string; yan: string; children: ReactNode }) {
  return (
    <div className="kart min-w-0 overflow-hidden">
      <div className="flex min-h-[57px] items-center justify-between gap-3 border-b border-cizgi px-5">
        <h3 className="flex items-center gap-[9px] text-[15px] font-semibold"><Simge ad="belge" />{baslik}</h3>
        <p className="min-w-0 truncate text-xs font-medium text-ikincil">{yan}</p>
      </div>
      <div className="flex flex-col items-center gap-4 bg-zemin px-[18px] py-[22px]">{children}</div>
    </div>
  );
}

function SayfaKutusu({ no, toplam, children }: { no: number; toplam: number; children: ReactNode }) {
  return (
    <div className="flex w-full max-w-[340px] flex-col items-center gap-2.5">
      {children}
      <p className="rounded-lg border border-cizgi bg-yuzey px-2.5 py-1 text-[11px] font-semibold text-ikincil">Sayfa {no} / {toplam}</p>
    </div>
  );
}

/** Özgün ve uyarlanmış sayfa üst üste; çizginin solu özgün, sağı uyarlanmış. Çizgi sürüklenir veya ok tuşuyla taşınır. */
function Kaydirici({ sayfalar, kagit }: { sayfalar: Sayfa[]; kagit: HazirKagit }) {
  const [x, setX] = useState(50);
  return (
    <div className="flex flex-col gap-4 rounded-[15px] bg-bar px-4 py-8">
      {kagit.sayfalar.map((_, i) => (
        <div key={i} className="grid items-start justify-center gap-x-8 gap-y-2 md:grid-cols-[1fr_minmax(0,340px)_1fr]">
          <p className="text-sm font-semibold text-ikincil md:text-right">{i === 0 && "Özgün"}</p>
          <div className="relative row-start-3 has-focus-visible:outline-3 has-focus-visible:outline-offset-8 has-focus-visible:outline-birincil md:row-start-auto [&_[role=alert]]:relative [&_[role=alert]]:z-20">
            {sayfalar[i] ? (
              <>
                <OzgunSayfa sayfa={sayfalar[i]} />
                <div className="absolute inset-0" style={{ clipPath: `inset(0 0 0 ${x}%)` }}>
                  <KagitOnizleme kagit={kagit} yalniz={i} />
                </div>
                <div aria-hidden className="absolute -inset-y-1.5 w-0.5 -translate-x-1/2 bg-neutral-900" style={{ left: `${x}%` }}>
                  <span className="absolute top-1/2 left-1/2 grid size-8 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full bg-neutral-900 text-sm font-bold whitespace-nowrap text-white">‹ ›</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={100}
                  step={5}
                  value={x}
                  onChange={(o) => setX(Number(o.target.value))}
                  aria-label="Karşılaştırma çizgisi: solda özgün, sağda uyarlanmış"
                  className="absolute inset-0 z-10 m-0 size-full cursor-col-resize touch-pan-y opacity-0"
                />
              </>
            ) : <KagitOnizleme kagit={kagit} yalniz={i} />}
          </div>
          <p className="row-start-2 text-right text-sm font-semibold md:row-start-auto md:text-left">{i === 0 && "Uyarlanmış"}</p>
        </div>
      ))}
    </div>
  );
}
