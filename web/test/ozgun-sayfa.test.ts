import { createCanvas, loadImage } from "@napi-rs/canvas";
import { expect, test } from "vitest";
import metinler from "../src/api/sahte/metinler.json";
import sayfalar from "../src/api/sahte/sayfalar.json";
import type { Sayfa } from "../src/api/tipler";
import { pikselAlani } from "../src/kagit/kirp";
import { sahteSayfaDosyasi } from "./yardim";

test.for(Object.entries(sayfalar) as [keyof typeof metinler, Sayfa[]][])("%s: her koyu iz bir parçanın içinde, parçalar çakışmaz", async ([id, liste]) => {
  for (const sayfa of liste) {
    const goruntu = await loadImage(sahteSayfaDosyasi(id, sayfa.no));
    expect([goruntu.width, goruntu.height]).toEqual([2480, 3508]); // A4, 300 dpi
    const c = createCanvas(goruntu.width, goruntu.height).getContext("2d");
    c.drawImage(goruntu, 0, 0);
    const alanlar = sayfa.parcalar.map((p) => pikselAlani(sayfa, p, goruntu));
    alanlar.forEach((a, i) => {
      for (const b of alanlar.slice(i + 1))
        expect(a.x < b.x + b.genislik && b.x < a.x + a.genislik && a.y < b.y + b.yukseklik && b.y < a.y + a.yukseklik).toBe(false);
    });
    // Parçalar silinince sayfada hiç iz kalmamalı.
    c.fillStyle = "#fff";
    for (const a of alanlar) c.fillRect(a.x, a.y, a.genislik, a.yukseklik);
    const { data } = c.getImageData(0, 0, goruntu.width, goruntu.height);
    let acikta = 0;
    for (let i = 0; i < data.length; i += 4) if (data[i]! < 250) acikta++;
    expect(acikta).toBe(0);
    expect(sayfa.parcalar.flatMap((p) => (p.tur === "soru" ? [p.soru_id] : [])).toSorted()).toEqual(metinler[id].map((m) => m.id).toSorted());
  }
});
