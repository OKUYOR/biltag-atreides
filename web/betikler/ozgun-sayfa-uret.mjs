// Sahte veri için uydurma "özgün" kâğıtları çizer: npm run sahte-sayfa
//
// Çizim ve parça koordinatları aynı değerlerden çıkar: her `parca()` çağrısı
// hem dikdörtgeni kaydeder hem de o dikdörtgenin içini çizer. Okul adları,
// amblem ve sorular uydurmadır.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { GlobalFonts, createCanvas } from "@napi-rs/canvas";

const kok = path.resolve(import.meta.dirname, "..");
GlobalFonts.registerFromPath(path.join(kok, "public/yazi-tipi/LiberationSans-Regular.ttf"), "Duz");
GlobalFonts.registerFromPath(path.join(kok, "betikler/yazi-tipi/LiberationSans-Bold.ttf"), "DuzKalin");
GlobalFonts.registerFromPath(path.join(kok, "betikler/yazi-tipi/LiberationSerif-Regular.ttf"), "Serifli");
GlobalFonts.registerFromPath(path.join(kok, "betikler/yazi-tipi/LiberationSerif-Bold.ttf"), "SerifliKalin");

const metinler = JSON.parse(readFileSync(path.join(kok, "src/api/sahte/metinler.json"), "utf8"));
const DPI = 300;
const MM = DPI / 25.4;
const PUNTO_MM = 25.4 / 72;
/** Harflerin taşan kenarları da parçanın içinde kalsın. */
const IC_PAY = 0.5;
const A4 = { genislik: 210, yukseklik: 297 };
const yuvarla = (s) => Math.round(s * 100) / 100;

function sayfaAc(kagitId, no, yaziTipi) {
  const tuval = createCanvas(Math.round(A4.genislik * MM), Math.round(A4.yukseklik * MM));
  const c = tuval.getContext("2d");
  c.fillStyle = "#fff";
  c.fillRect(0, 0, tuval.width, tuval.height);
  c.scale(MM, MM); // bundan sonra birim milimetre
  c.fillStyle = c.strokeStyle = "#111";
  c.lineWidth = 0.4;
  const parcalar = [];

  const yaz = (metin, x, taban, punto, { kalin = false, hiza = "left" } = {}) => {
    c.font = `${punto * PUNTO_MM}px ${yaziTipi}${kalin ? "Kalin" : ""}`;
    c.textAlign = hiza;
    c.fillText(metin, x, taban);
  };

  const parca = (bilgi, x, y, genislik, yukseklik, ciz) => {
    parcalar.push({
      id: `p${parcalar.length + 1}`,
      ...bilgi,
      x_mm: yuvarla(x),
      y_mm: yuvarla(y),
      genislik_mm: yuvarla(genislik),
      yukseklik_mm: yuvarla(yukseklik),
      sabit: bilgi.sabit ?? false,
    });
    c.save();
    ciz?.(x, y, genislik, yukseklik);
    c.restore();
    return y + yukseklik;
  };
  const koru = (x, y, g, h, ciz, sabit = false) => parca({ tur: "koru", sabit }, x, y, g, h, ciz);

  /** Soru metnini genişliğe göre satırlara böler, çizer, dikdörtgenini kaydeder. */
  const soru = (sira, x, y, genislik, punto) => {
    const s = metinler[kagitId][sira - 1];
    const satirBoyu = punto * PUNTO_MM * 1.3;
    c.font = `${punto * PUNTO_MM}px ${yaziTipi}`;
    const satirlar = [""];
    for (const kelime of `${s.etiket} ${s.asil_metin}`.split(" ")) {
      const aday = `${satirlar.at(-1)} ${kelime}`.trim();
      if (c.measureText(aday).width <= genislik - 2 * IC_PAY) satirlar[satirlar.length - 1] = aday;
      else satirlar.push(kelime);
    }
    return parca(
      { tur: "soru", soru_id: s.id, ozgun_punto: punto },
      x, y, genislik, satirlar.length * satirBoyu,
      () => satirlar.forEach((m, i) => yaz(m, x + IC_PAY, y + i * satirBoyu + punto * PUNTO_MM, punto)),
    );
  };

  const siklar = (sira, x, y, genislik, punto) => {
    const liste = metinler[kagitId][sira - 1].siklar;
    return koru(x, y, genislik, 6, () =>
      liste.forEach((m, i) =>
        yaz(`${"ABCD"[i]}) ${m}`, x + 4 + (i * genislik) / liste.length, y + 4.5, punto)));
  };

  const bitir = () => {
    writeFileSync(path.join(kok, `public/sahte/${kagitId}-${no}.png`), tuval.toBuffer("image/png"));
    return {
      no,
      genislik_mm: A4.genislik,
      yukseklik_mm: A4.yukseklik,
      gorsel: `/api/v1/kagitlar/${kagitId}/sayfalar/${no}`,
      parcalar,
    };
  };
  return { c, yaz, koru, soru, siklar, bitir };
}

const daire = (c, x, y, r, dolu = false) => {
  c.beginPath();
  c.arc(x, y, r, 0, Math.PI * 2);
  if (dolu) c.fill();
  c.stroke();
};

function tekSutun() {
  const { c, yaz, koru, soru, siklar, bitir } = sayfaAc("kagit-001", 1, "Duz");
  koru(12, 10, 186, 32, (x, y, g, h) => {
    daire(c, x + 12, y + 11, 9); // uydurma amblem
    daire(c, x + 12, y + 11, 5, true);
    yaz("ÖRNEK DENEME İLKOKULU", 105, y + 8, 15, { kalin: true, hiza: "center" });
    yaz("3. Sınıf Matematik Çalışma Kâğıdı", 105, y + 15, 12, { hiza: "center" });
    yaz("Adı Soyadı: ......................................................", x + 2, y + 27, 11);
    yaz("No: ..............", x + 145, y + 27, 11);
    c.strokeRect(x + 0.5, y + 0.5, g - 1, h - 1);
  });

  soru(1, 15, 50, 120, 12);
  koru(140, 47, 55, 32, (x, y) => {
    for (let i = 0; i < 8; i++) { // cevizler
      const [cx, cy] = [x + 8 + (i % 4) * 13, y + 9 + Math.floor(i / 4) * 14];
      daire(c, cx, cy, 5);
      c.beginPath();
      c.moveTo(cx, cy - 5);
      c.quadraticCurveTo(cx - 3, cy, cx, cy + 5);
      c.stroke();
    }
  });

  soru(2, 15, 92, 120, 12);
  koru(140, 89, 55, 32, (x, y) => {
    for (let i = 0; i < 4; i++) { // balonlar
      const cx = x + 8 + i * 13;
      daire(c, cx, y + 9, 5, i % 2 === 0);
      c.beginPath();
      c.moveTo(cx, y + 14);
      c.lineTo(cx + 2, y + 29);
      c.stroke();
    }
  });

  const s3 = soru(3, 15, 132, 180, 12);
  siklar(3, 15, s3 + 3, 180, 12);

  const s4 = soru(4, 15, 172, 180, 12);
  koru(60, s4 + 3, 60, 30, (x, y) => {
    c.beginPath();
    c.moveTo(x + 30, y + 1);
    c.lineTo(x + 2, y + 28);
    c.lineTo(x + 58, y + 28);
    c.closePath();
    c.moveTo(x + 30, y + 1);
    c.lineTo(x + 30, y + 28);
    c.stroke();
  });

  soru(5, 15, 222, 180, 12);
  koru(95, 284, 20, 6, () => yaz("- 1 -", 105, 288.5, 10, { hiza: "center" }), true);
  return bitir();
}

function ikiSutun() {
  const { c, yaz, koru, soru, siklar, bitir } = sayfaAc("kagit-002", 1, "Serifli");
  const [sol, sag, g] = [12, 112, 86];
  koru(12, 10, 186, 24, (x, y, gen, h) => {
    yaz("HAYALİ ETÜT MERKEZİ", x + 2, y + 8, 14, { kalin: true });
    yaz("4. Sınıf · Dört İşlem Problemleri", x + 2, y + 15, 11);
    yaz("Ad Soyad: ..........................................", x + gen - 2, y + 8, 11, { hiza: "right" });
    c.fillRect(x + 0.5, y + h - 2, gen - 1, 0.8);
  });

  soru(1, sol, 44, g, 11);
  soru(2, sol, 122, g, 11);
  soru(3, sol, 204, g, 11);

  soru(4, sag, 44, 54, 11);
  koru(sag + 57, 42, 29, 24, (x, y) => {
    c.strokeRect(x + 2, y + 12, 25, 11); // yumurta sepeti
    for (let i = 0; i < 4; i++) {
      c.beginPath();
      c.ellipse(x + 5.5 + i * 6, y + 7.5, 2.5, 3.8, 0, 0, Math.PI * 2);
      c.stroke();
    }
  });
  const s5 = soru(5, sag, 122, g, 11);
  siklar(5, sag, s5 + 3, g, 11);
  soru(6, sag, 204, g, 11);

  koru(80, 284, 50, 6, () => yaz("Hayali Etüt · Sayfa 1", 105, 288.5, 9, { hiza: "center" }), true);
  return bitir();
}

mkdirSync(path.join(kok, "public/sahte"), { recursive: true });
const sonuc = { "kagit-001": [tekSutun()], "kagit-002": [ikiSutun()] };
writeFileSync(path.join(kok, "src/api/sahte/sayfalar.json"), `${JSON.stringify(sonuc, null, 2)}\n`);
console.log("2 sayfa ve parça koordinatları yazıldı.");
