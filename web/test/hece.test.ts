import { expect, test } from "vitest";
import { HECE_RENKLERI, heceParcalari, heceler } from "../src/kagit/hece";

test.each([
  "ce-vi-zi", "kar-de-şi-ne", "ver-di", "kır-mı-zı", "Türk-çe", "kork-tu", "alt-lık", "kont-rol", "sa-at", "a-ra-ba", "o-ku-lu",
  "İ-rem", "I-şıl", "Çiğ-dem", "a-ğaç", "o-to-büs-te", "kal-mış-tır", "üç", "a", "kâ-ğıt", "AR-KA-DAŞ", "öğ-ren-ci",
  "A-li'-nin", "I-şı-l'ın", "Şu-le'-nin", "Pı-na-r’ın",
])("%s", (beklenen) => {
  expect(heceler(beklenen.replaceAll("-", "")).join("-")).toBe(beklenen);
});

test("ünlüsü olmayan kelime bölünmez", () => {
  expect(heceler("cm")).toEqual(["cm"]);
});

test("renkler her kelimede baştan başlar, sayı ve işaret renksizdir, harf kaybolmaz", () => {
  const satir = "Ali'nin 48 cevizi var: 6 × 4 ÷ 3, 15'ini verdi.";
  const parcalar = heceParcalari(satir);
  expect(parcalar.map((p) => p.metin).join("")).toBe(satir);
  const renk = (metin: string) => parcalar.find((p) => p.metin === metin)?.renk;
  const [bir, iki] = HECE_RENKLERI;
  expect([renk("A"), renk("li'"), renk("nin"), renk("ce"), renk("vi"), renk("var")]).toEqual([bir, iki, bir, bir, iki, bir]);
  for (const p of parcalar) expect(p.renk === undefined, p.metin).toBe(!/\p{L}/u.test(p.metin));
});
