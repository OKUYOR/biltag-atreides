// Kayma kuralı (docs/moduller/kagit-ciktisi.md). Saf fonksiyon: parçaları ve yeni
// metin boylarını alır, her parçanın yeni yerini ve sayfasını döndürür.
import type { Parca, Sayfa } from "../api/tipler";

/** Ek sayfanın üst boşluğu ve `sabit` parça yoksa sayfa dibindeki boşluk. */
export const KENAR_MM = 10;
/** İçerik ile altındaki `sabit` parça arasında kalan en az boşluk. */
const SABIT_BOSLUK_MM = 2;
/**
 * En alttaki sorunun altında korunan işlem yeri: özgün boşluk, en çok ISLEM_YERI_MM.
 * KENAR_MM'den küçük boşluk işlem yeri değil, sayfa kenarı sayılır.
 */
export const ISLEM_YERI_MM = 30;
/** Ölçülerdeki yuvarlama payı. */
const PAY = 0.05;

export interface YerlesmisParca {
  parca: Parca;
  /** Parçanın görüntüsünün kesileceği özgün sayfa. */
  kaynak_no: number;
  y_mm: number;
  yukseklik_mm: number;
}
export interface CiktiSayfasi {
  kaynak_no: number;
  ek: boolean;
  genislik_mm: number;
  yukseklik_mm: number;
  parcalar: YerlesmisParca[];
}

export class SigmayanParcaHatasi extends Error {
  constructor(readonly sayfaNo: number, readonly parca: Parca) {
    super(
      `${sayfaNo}. sayfadaki bir ${parca.tur === "soru" ? "soru metni" : "bölüm"} boş sayfaya bile sığmıyor. ` +
        "Soruyu kısaltın veya \"değiştirme\" olarak işaretleyin.",
    );
    this.name = "SigmayanParcaHatasi";
  }
}

/** Yerleştirilecek parça: özgün yeri (`y`, `boy`) ve yeni boyu. */
interface Oge {
  parca: Parca;
  x: number;
  sag: number;
  y: number;
  boy: number;
  yeniBoy: number;
  /** Altında başka parça yoksa korunacak işlem yeri, varsa 0. */
  islemYeri: number;
}

const yatayCakisir = (a: Oge, b: Oge) => a.x < b.sag - PAY && b.x < a.sag - PAY;
const dikeyCakisir = (a: Oge, b: Oge) => a.y < b.y + b.boy - PAY && b.y < a.y + a.boy - PAY;

/**
 * Soruları sütunlara ayırır. Birbirinden ayrık iki soruyu birden kesen geniş
 * sorular sütun sayılmaz, `genis` içinde döner.
 */
function sutunlar(sorular: Oge[]): { sutun: Oge[][]; genis: Oge[] } {
  const genis = sorular.filter((s) => {
    const kestigi = sorular.filter((d) => d !== s && yatayCakisir(s, d));
    return kestigi.some((a) => kestigi.some((b) => !yatayCakisir(a, b)));
  });
  const sutun: Oge[][] = [];
  let sag = -Infinity;
  for (const s of sorular.filter((o) => !genis.includes(o)).sort((a, b) => a.x - b.x)) {
    if (s.x < sag - PAY) sutun.at(-1)!.push(s);
    else sutun.push([s]);
    sag = Math.max(sag, s.sag);
  }
  return { sutun, genis };
}

/** Yan resim → sorusu. Yalnızca aynı sütunda, soruyla yan yana duran `koru` parçaları. */
function yanResimleriBagla(ogeler: Oge[]): Map<Oge, Oge> {
  const bag = new Map<Oge, Oge>();
  const { sutun, genis } = sutunlar(ogeler.filter((o) => o.parca.tur === "soru"));
  for (const k of ogeler) {
    if (k.parca.tur !== "koru") continue;
    const uzaklik = (s: Oge[]) => Math.max(Math.min(...s.map((o) => o.x)) - k.sag, k.x - Math.max(...s.map((o) => o.sag)));
    const sirali = sutun.map((s) => ({ s, u: uzaklik(s) })).sort((a, b) => a.u - b.u);
    const icinde = sirali.filter(({ u }) => u < -PAY);
    // İki sütuna birden uzanan parça (ör. geniş tablo) hiçbirinin yan resmi değildir.
    const adaylar = [...(icinde.length > 1 ? [] : (sirali[0]?.s ?? [])), ...genis];
    const sahip = adaylar
      .filter((s) => dikeyCakisir(s, k) && !yatayCakisir(s, k))
      .sort((a, b) => a.y - b.y)[0];
    if (sahip) bag.set(k, sahip);
  }
  return bag;
}

/** Bir sayfanın akan parçalarını yerleştirir; sığmayanları ek sayfalara taşır. */
function akit(ogeler: Oge[], bag: Map<Oge, Oge>, sayfa: Sayfa, altSinir: number, ek: boolean): Map<Oge, number>[] {
  const sira = [...ogeler].sort((a, b) => a.y - b.y);
  // `o`yu iten parçalar: üstünde başlayan ve yatayda çakışanlar.
  const ustundekiler = new Map(sira.map((o, i) => [o, sira.slice(0, i).filter((u) => yatayCakisir(u, o))]));

  const yer = new Map<Oge, number>();
  const bul = (o: Oge): number => {
    const bilinen = yer.get(o);
    if (bilinen !== undefined) return bilinen;
    let y = o.y;
    // Özgün aradaki boşluk korunur: çocuk orada işlem yapar.
    for (const u of ustundekiler.get(o)!) y = Math.max(y, bul(u) + u.yeniBoy + (o.y - u.y - u.boy));
    const sahip = bag.get(o);
    if (sahip && ustundekiler.has(sahip)) y = Math.max(y, o.y + bul(sahip) - sahip.y);
    yer.set(o, y);
    return y;
  };
  sira.forEach(bul);

  const tasan = new Set(
    sira.filter((o) => {
      const oynamadi = yer.get(o)! - o.y < PAY && o.yeniBoy - o.boy < PAY;
      return (ek || !oynamadi) && yer.get(o)! + o.yeniBoy + o.islemYeri > altSinir + PAY;
    }),
  );
  if (tasan.size === 0) return [yer];
  const ilkTasan = [...tasan][0]!;

  // Taşanın altındaki zincir ve yan resim/soru çiftleri birlikte taşınır.
  for (let onceki = -1; onceki !== tasan.size; ) {
    onceki = tasan.size;
    for (const o of sira) {
      const sahip = bag.get(o);
      if (sahip && ustundekiler.has(sahip) && (tasan.has(o) || tasan.has(sahip))) tasan.add(o).add(sahip);
      if (ustundekiler.get(o)!.some((u) => tasan.has(u))) tasan.add(o);
    }
  }
  if (ek && tasan.size === sira.length) {
    // Boş sayfada bile yer yetmiyorsa önce işlem yerinden vazgeçilir; metin hiçbir zaman kırpılmaz.
    if (sira.every((o) => o.islemYeri === 0)) throw new SigmayanParcaHatasi(sayfa.no, ilkTasan.parca);
    for (const o of sira) o.islemYeri = 0;
    return akit(ogeler, bag, sayfa, altSinir, ek);
  }

  // Ek sayfada aynı kurallar, en üstteki parça KENAR_MM'den başlayacak biçimde yeniden uygulanır.
  const kaydir = Math.min(...[...tasan].map((o) => o.y)) - KENAR_MM;
  const yeni = new Map([...tasan].map((o) => [o, { ...o, y: o.y - kaydir }]));
  const yeniBag = new Map([...tasan].flatMap((o) => (bag.has(o) ? [[yeni.get(o)!, yeni.get(bag.get(o)!)!] as const] : [])));
  for (const o of tasan) yer.delete(o);
  return [yer, ...akit([...yeni.values()], yeniBag, sayfa, sayfa.yukseklik_mm - KENAR_MM, true)];
}

/**
 * @param yeniBoy Değişen `soru` parçasının ölçülmüş metin boyu; değişmeyen parça için `undefined`.
 */
export function yerlestir(
  sayfalar: Sayfa[],
  yeniBoy: (sayfa: Sayfa, parca: Parca) => number | undefined,
): CiktiSayfasi[] {
  return sayfalar.flatMap((sayfa) => {
    const sabitler = sayfa.parcalar.filter((p) => p.sabit);
    const ogeler = sayfa.parcalar
      .filter((p) => !p.sabit)
      .map((parca): Oge => ({
        parca,
        x: parca.x_mm,
        sag: parca.x_mm + parca.genislik_mm,
        y: parca.y_mm,
        boy: parca.yukseklik_mm,
        yeniBoy: Math.max(parca.yukseklik_mm, yeniBoy(sayfa, parca) ?? 0),
        islemYeri: 0,
      }));
    const altSinir = Math.min(
      sayfa.yukseklik_mm - KENAR_MM,
      ...sabitler.filter((p) => p.y_mm > sayfa.yukseklik_mm / 2).map((p) => p.y_mm - SABIT_BOSLUK_MM),
    );
    const bag = yanResimleriBagla(ogeler);
    for (const o of ogeler) {
      const bosluk = altSinir - o.y - o.boy;
      const enAltta = !bag.has(o) && !ogeler.some((b) => b !== o && b.y > o.y && yatayCakisir(o, b));
      if (enAltta && bosluk >= KENAR_MM) o.islemYeri = Math.min(bosluk, ISLEM_YERI_MM);
    }
    return akit(ogeler, bag, sayfa, altSinir, false).map(
      (yer, i): CiktiSayfasi => ({
        kaynak_no: sayfa.no,
        ek: i > 0,
        genislik_mm: sayfa.genislik_mm,
        yukseklik_mm: sayfa.yukseklik_mm,
        parcalar: [
          ...[...yer].map(([o, y]) => ({ parca: o.parca, kaynak_no: sayfa.no, y_mm: y, yukseklik_mm: o.yeniBoy })),
          ...(i === 0 ? sabitler : []).map((p) => ({
            parca: p, kaynak_no: sayfa.no, y_mm: p.y_mm, yukseklik_mm: p.yukseklik_mm,
          })),
        ],
      }),
    );
  });
}

export const ISARET = { genislik_mm: 12, yukseklik_mm: 5 } as const;

/** □ ve sıra numarasının yeri: sağ alt, doluysa sol alt, o da doluysa dipten yukarı ilk boş yer. */
export function isaretYeri(sayfa: CiktiSayfasi): { x_mm: number; y_mm: number } {
  const bos = (x: number, y: number) =>
    sayfa.parcalar.every(
      ({ parca: p, y_mm, yukseklik_mm }) =>
        x >= p.x_mm + p.genislik_mm || p.x_mm >= x + ISARET.genislik_mm ||
        y >= y_mm + yukseklik_mm || y_mm >= y + ISARET.yukseklik_mm,
    );
  const sol = 5;
  const sag = sayfa.genislik_mm - 5 - ISARET.genislik_mm;
  const dip = sayfa.yukseklik_mm - 4.5 - ISARET.yukseklik_mm;
  for (let y = dip; y >= 5; y -= 1) {
    for (const x of [sag, sol]) if (bos(x, y)) return { x_mm: x, y_mm: y };
    for (let x = sag; x >= sol; x -= 1) if (bos(x, y)) return { x_mm: x, y_mm: y };
  }
  throw new Error("Sayfada işaret için boş yer yok.");
}
