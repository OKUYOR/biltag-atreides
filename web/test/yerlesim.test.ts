import { describe, expect, test } from "vitest";
import type { Parca, Sayfa } from "../src/api/tipler";
import { rastgele } from "./rastgele";
import { type CiktiSayfasi, ISARET, ISLEM_YERI_MM, KENAR_MM, SigmayanParcaHatasi, isaretYeri, yerlestir } from "../src/kagit/yerlesim";

type Yer = [x: number, y: number, genislik: number, yukseklik: number];
const koru = (id: string, [x_mm, y_mm, genislik_mm, yukseklik_mm]: Yer, sabit = false): Parca => ({
  id, tur: "koru", x_mm, y_mm, genislik_mm, yukseklik_mm, sabit,
});
const soru = (id: string, yer: Yer): Parca => ({ ...koru(id, yer), tur: "soru", soru_id: `s-${id}`, ozgun_punto: 12 });
const sayfa = (parcalar: Parca[], no = 1): Sayfa => ({ no, genislik_mm: 210, yukseklik_mm: 297, gorsel: "", parcalar });

const diz = (sayfalar: Sayfa[], boylar: Record<string, number> = {}) => yerlestir(sayfalar, (_, p) => boylar[p.id]);
/** id → [çıktı sayfası sırası, y] */
const yerler = (cikti: CiktiSayfasi[]) =>
  Object.fromEntries(cikti.flatMap((s, i) => s.parcalar.map((p) => [p.parca.id, [i, Math.round(p.y_mm * 100) / 100]])));

const tekSutun = sayfa([
  koru("baslik", [10, 10, 190, 30]),
  soru("q1", [15, 50, 120, 12]),
  koru("resim1", [140, 46, 55, 34]),
  soru("q2", [15, 100, 120, 12]),
  koru("resim2", [140, 96, 55, 34]),
  koru("sik2", [15, 116, 100, 8]),
  koru("no", [95, 284, 20, 5], true),
]);

describe("kayma kuralı", () => {
  test("metin uzamazsa hiçbir parça kıpırdamaz, kısalırsa yukarı çıkmaz", () => {
    for (const boylar of [{}, { q1: 4, q2: 4 }] as Record<string, number>[]) {
      const cikti = diz([tekSutun], boylar);
      expect(cikti).toHaveLength(1);
      for (const p of cikti[0]!.parcalar) {
        expect(p.y_mm).toBe(p.parca.y_mm);
        expect(p.yukseklik_mm).toBe(p.parca.yukseklik_mm);
      }
    }
  });

  test("soru uzayınca yanındaki resim kıpırdamaz, alttakiler aradaki boşluğu koruyarak iner", () => {
    const y = yerler(diz([tekSutun], { q1: 32 }));
    expect(y.resim1).toEqual([0, 46]);
    expect(y.q2).toEqual([0, 120]);
    expect(y.sik2).toEqual([0, 136]);
    expect(y.baslik).toEqual([0, 10]);
  });

  test("aşağı itilen sorunun yan resmi sorusuyla birlikte iner", () => {
    expect(yerler(diz([tekSutun], { q1: 32 })).resim2).toEqual([0, 116]);
    expect(yerler(diz([tekSutun], { q2: 32 })).resim2).toEqual([0, 96]);
  });

  test("sabit parça yerinde kalır", () => {
    expect(yerler(diz([tekSutun], { q1: 60, q2: 60 })).no).toEqual([0, 284]);
  });

  const ikiSutun = sayfa([
    koru("baslik", [10, 10, 190, 20]),
    soru("sol1", [10, 40, 60, 10]), koru("solresim", [72, 38, 28, 20]), soru("sol2", [10, 90, 90, 10]),
    koru("sagikon", [110, 38, 12, 12]), soru("sag1", [125, 40, 75, 10]), soru("sag2", [110, 90, 90, 10]),
    koru("sagresim2", [150, 180, 50, 20]), soru("sag3", [110, 180, 38, 10]),
    koru("alt", [10, 215, 190, 8]),
  ]);

  test("iki sütunda bir sütun uzayınca diğeri kıpırdamaz", () => {
    const sol = yerler(diz([ikiSutun], { sol1: 30 }));
    expect(sol).toMatchObject({ solresim: [0, 38], sol2: [0, 110], sagikon: [0, 38], sag1: [0, 40], sag2: [0, 90], sag3: [0, 180], sagresim2: [0, 180] });
    const sag = yerler(diz([ikiSutun], { sag1: 30 }));
    expect(sag).toMatchObject({ sol1: [0, 40], solresim: [0, 38], sol2: [0, 90], sagikon: [0, 38], sag2: [0, 110], sag3: [0, 200], sagresim2: [0, 200] });
  });

  test("iki sütunun altındaki geniş parça uzun olan sütuna göre iner", () => {
    expect(yerler(diz([ikiSutun], { sol1: 13, sag1: 15 })).alt).toEqual([0, 220]);
  });
});

describe("taşma", () => {
  test("sığmayan parça, altındakiler ve yan resim ek sayfaya birlikte geçer; aralıklar korunur", () => {
    const cikti = diz([tekSutun], { q1: 180 });
    expect(cikti.map((s) => s.ek)).toEqual([false, true]);
    expect(yerler(cikti)).toEqual({
      baslik: [0, 10], q1: [0, 50], resim1: [0, 46], no: [0, 284],
      resim2: [1, KENAR_MM], q2: [1, KENAR_MM + 4], sik2: [1, KENAR_MM + 20],
    });
  });

  test("yalnızca resim sığmıyorsa sorusu da onunla geçer", () => {
    const s = sayfa([soru("q1", [15, 20, 120, 10]), soru("q2", [15, 200, 120, 10]), koru("r2", [140, 200, 50, 70])]);
    const y = yerler(diz([s], { q1: 40 }));
    expect(y).toEqual({ q1: [0, 20], q2: [1, KENAR_MM], r2: [1, KENAR_MM] });
  });

  test("bir sütun taşınca diğer sütun ilk sayfada kalır", () => {
    const s = sayfa([soru("sol1", [10, 40, 90, 10]), soru("sol2", [10, 200, 90, 10]), soru("sag1", [110, 40, 90, 10]), soru("sag2", [110, 200, 90, 10])]);
    expect(yerler(diz([s], { sol1: 100 }))).toEqual({ sol1: [0, 40], sol2: [1, KENAR_MM], sag1: [0, 40], sag2: [0, 200] });
  });

  test("ek sayfa, taştığı sayfanın hemen ardına girer", () => {
    const iki = sayfa([soru("z1", [15, 50, 180, 10])], 2);
    const cikti = diz([tekSutun, iki], { q1: 180 });
    expect(cikti.map((s) => [s.kaynak_no, s.ek])).toEqual([[1, false], [1, true], [2, false]]);
  });

  test("bir ek sayfa yetmezse ikincisi açılır", () => {
    const s = sayfa([soru("a", [15, 20, 180, 10]), soru("b", [15, 100, 180, 10]), soru("c", [15, 200, 180, 10])]);
    expect(yerler(diz([s], { a: 200, b: 200, c: 200 }))).toEqual({ a: [0, 20], b: [1, KENAR_MM], c: [2, KENAR_MM] });
  });

  test("sayfa dibinde yerinden oynamayan özgün içerik taşınmaz", () => {
    const s = sayfa([soru("q", [15, 50, 180, 10]), koru("dip", [15, 286, 40, 8])]);
    expect(diz([s])).toHaveLength(1);
  });

  test("boş sayfaya da sığmayan parçada açık hata verilir", () => {
    expect(() => diz([tekSutun], { q1: 290 })).toThrow(SigmayanParcaHatasi);
  });
});

describe("en alttaki sorunun işlem yeri", () => {
  const s = (y: number) => sayfa([soru("q1", [15, 40, 180, 10]), soru("q2", [15, y, 180, 10])]);

  test(`özgün boşluğun en çok ${ISLEM_YERI_MM} mm'si korunur, kalmıyorsa soru ek sayfaya geçer`, () => {
    // Alt sınır 287: q2 247'de biterse altında 40, 257'de biterse 30 mm kalır.
    expect(yerler(diz([s(200)], { q1: 47 })).q2).toEqual([0, 237]);
    expect(yerler(diz([s(200)], { q1: 57 })).q2).toEqual([0, 247]);
    expect(yerler(diz([s(200)], { q1: 58 })).q2).toEqual([1, KENAR_MM]);
  });

  test("özgünde zaten dar olan boşluk kadar yer istenir; kenar payı işlem yeri sayılmaz", () => {
    expect(yerler(diz([s(257)], { q1: 11 })).q2).toEqual([1, KENAR_MM]); // 20 mm vardı, 19 kalırdı
    expect(yerler(diz([s(270)], { q1: 15 })).q2).toEqual([0, 275]); // 7 mm kenardı
  });

  test("boş sayfaya işlem yeriyle sığmayan metin hata vermez", () => {
    expect(yerler(diz([s(200)], { q2: 265 }))).toEqual({ q1: [0, 40], q2: [1, KENAR_MM] });
  });
});

describe("işaret", () => {
  test("parçaların üstüne binmez: sağ alt, doluysa sol alt", () => {
    const sag = isaretYeri(diz([tekSutun])[0]!);
    expect(sag.x_mm).toBe(210 - 5 - ISARET.genislik_mm);
    const sol = isaretYeri(diz([sayfa([koru("k", [150, 280, 60, 15])])])[0]!);
    expect(sol.x_mm).toBe(5);
  });
});

// Sabit tohum: hata çıkarsa test adındaki tohumla aynı sayfa yeniden üretilir.
function rastgeleSayfa(tohum: number) {
  const r = rastgele(tohum);
  const ara = (en: number, cok: number) => Math.round((en + r() * (cok - en)) * 10) / 10;
  const parcalar: Parca[] = [];
  const boylar: Record<string, number> = {};
  if (r() < 0.8) parcalar.push(koru("baslik", [10, 8, 190, ara(10, 35)]));
  const iki = r() < 0.5;
  for (const [s, x, g] of (iki ? [[0, 10, 90], [1, 110, 90]] : [[0, 10, 190]]) as [number, number, number][]) {
    let y = ara(46, 60);
    for (let i = 0; y < 240; i++) {
      const id = `${s}-${i}`;
      const h = ara(5, 20);
      const resim = r() < 0.4;
      const yazi = resim ? g * 0.6 : g;
      parcalar.push(soru(`q${id}`, [x, y, yazi, h]));
      if (r() < 0.8) boylar[`q${id}`] = ara(3, r() < 0.1 ? 150 : 45);
      let dip = y + h;
      if (resim) {
        const rh = ara(8, 30);
        parcalar.push(koru(`r${id}`, [x + yazi + 2, y, g - yazi - 2, rh]));
        dip = Math.max(dip, y + rh);
      }
      if (r() < 0.4) {
        parcalar.push(koru(`s${id}`, [x, dip + 2, g, 6]));
        dip += 8;
      }
      y = dip + ara(3, 40);
    }
  }
  if (r() < 0.7) parcalar.push(koru("no", [95, 287, 20, 5], true));
  return { sayfa: sayfa(parcalar), boylar };
}

test("rastgele 1000 sayfa (tohum 1-1000): parça kaybolmaz, çakışmaz, sayfadan taşmaz, resim sorusundan ayrılmaz", () => {
  let ekSayfa = 0;
  for (let tohum = 1; tohum <= 1000; tohum++) {
    const { sayfa: s, boylar } = rastgeleSayfa(tohum);
    const not = `tohum ${tohum}`;
    const cikti = diz([s], boylar);
    ekSayfa += cikti.length - 1;

    const idler = cikti.flatMap((c) => c.parcalar.map((p) => p.parca.id));
    expect(idler.toSorted(), not).toEqual(s.parcalar.map((p) => p.id).toSorted());

    for (const c of cikti) {
      c.parcalar.forEach((a, i) => {
        expect(a.yukseklik_mm, not).toBeGreaterThanOrEqual(a.parca.yukseklik_mm);
        expect(a.y_mm, not).toBeGreaterThanOrEqual(0);
        const oynamadi = a.y_mm === a.parca.y_mm && a.yukseklik_mm === a.parca.yukseklik_mm;
        if (!oynamadi || c.ek) expect(a.y_mm + a.yukseklik_mm, not).toBeLessThanOrEqual(287.1);
        for (const b of c.parcalar.slice(i + 1)) {
          const cakisir =
            a.parca.x_mm < b.parca.x_mm + b.parca.genislik_mm && b.parca.x_mm < a.parca.x_mm + a.parca.genislik_mm &&
            a.y_mm < b.y_mm + b.yukseklik_mm - 0.01 && b.y_mm < a.y_mm + a.yukseklik_mm - 0.01;
          expect(cakisir, `${not}: ${a.parca.id} ile ${b.parca.id}`).toBe(false);
        }
        if (a.parca.id.startsWith("r")) {
          const soruYeri = c.parcalar.find((p) => p.parca.id === a.parca.id.replace("r", "q"));
          expect(soruYeri?.y_mm, `${not}: ${a.parca.id}`).toBeCloseTo(a.y_mm, 5);
        }
      });
    }
  }
  expect(ekSayfa).toBeGreaterThan(100); // taşma gerçekten denendi
});
