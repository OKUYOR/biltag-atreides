// Fotoğraftan gelen lekeli sayfada PDF üretim süresi ve dosya boyutu.
// Sınır: 10 saniye ve 10 MB.
import { createCanvas, loadImage } from "@napi-rs/canvas";
import { expect, test } from "vitest";
import { sahteApi } from "../src/api/sahte/sunucu";
import { kagidiHazirla } from "../src/kagit/hazirla";
import { font, pdfUret, sahteSayfaDosyasi, tuvalAc } from "./yardim";
import { rastgele } from "./rastgele";

/**
 * Temizliği iyi çıkmamış bir fotoğraf: kâğıt rengi, gölge, lekeler ve piksel gürültüsü.
 * Gürültü PNG için en kötü durumdur.
 */
async function lekelendir(yol: string) {
  const g = await loadImage(yol);
  const tuval = createCanvas(g.width, g.height);
  const c = tuval.getContext("2d");
  c.drawImage(g, 0, 0);
  const r = rastgele(7);
  for (let i = 0; i < 60; i++) {
    const [x, y, yaricap] = [r() * g.width, r() * g.height, 20 + r() * 200];
    const leke = c.createRadialGradient(x, y, 0, x, y, yaricap);
    leke.addColorStop(0, `rgba(120, 95, 60, ${0.1 + r() * 0.25})`);
    leke.addColorStop(1, "rgba(120, 95, 60, 0)");
    c.fillStyle = leke;
    c.fillRect(x - yaricap, y - yaricap, 2 * yaricap, 2 * yaricap);
  }
  const veri = c.getImageData(0, 0, g.width, g.height);
  for (let i = 0; i < veri.data.length; i += 4) {
    const golge = 1 - 0.25 * ((i / 4) % g.width) / g.width;
    const gurultu = (r() - 0.5) * 16;
    for (let k = 0; k < 3; k++) veri.data[i + k] = veri.data[i + k]! * golge * [0.97, 0.95, 0.9][k]! + gurultu + (r() - 0.5) * 6;
  }
  c.putImageData(veri, 0, 0);
  return tuval;
}

test("lekeli, fotoğraf benzeri sayfa 10 saniye ve 10 MB sınırının altında kalır", async () => {
  const sayfalar = (await sahteApi.kagit("kagit-001")).sayfalar!;
  const yol = sahteSayfaDosyasi("kagit-001", 1);
  for (const [ad, goruntu] of [["temiz", await loadImage(yol)], ["lekeli", await lekelendir(yol)]] as const) {
    const basla = performance.now();
    const kagit = kagidiHazirla({ baski: await sahteApi.baski("uk-kagit-001-1"), sayfalar, goruntuler: new Map([[1, goruntu]]), font, tuvalAc });
    const kesme = performance.now() - basla;
    const pdf = await pdfUret(kagit);
    const sure = performance.now() - basla;
    console.log(`${ad}: kesme ${(kesme / 1000).toFixed(2)} sn, toplam ${(sure / 1000).toFixed(2)} sn, ${(pdf.length / 1e6).toFixed(2)} MB`);
    expect.soft(sure, `${ad} süre`).toBeLessThan(10_000);
    expect.soft(pdf.length, `${ad} boyut`).toBeLessThan(10_000_000);
  }
});
