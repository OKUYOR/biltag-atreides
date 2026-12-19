import { beforeEach, expect, test } from "vitest";
import { sahteApi as api, sahteyiSifirla } from "../src/api/sahte/sunucu";

beforeEach(() => sahteyiSifirla());

const dosya = (ad: string) => new File(["x"], ad);

async function uyarlanmis() {
  const { kagit, sorular } = await api.kagitYukle({ dosya: dosya("kagit.jpg"), baslik: "Deneme", sinif: 3 });
  await api.sorulariOnayla(kagit.id, { sorular: sorular.map(({ id, asil_metin, atla }) => ({ id, asil_metin, atla })) });
  await api.uyarla(kagit.id, ["ogr-a", "ogr-b"]);
  let sonuc = await api.kagit(kagit.id);
  for (let i = 0; sonuc.kagit.durum === "uyarlaniyor" && i < 10; i++) sonuc = await api.kagit(kagit.id);
  return sonuc;
}

test("uyarlama öğrenci öğrenci ilerler, ceviz sorusu 33 ve 63 ile durdurulur", async () => {
  const sonuc = await uyarlanmis();
  expect(sonuc.kagit.durum).toBe("hazir");
  expect(sonuc.ilerleme).toBeNull();
  const [a, b] = sonuc.uyarlanmis_kagitlar;
  expect([a!.durum, b!.durum]).toEqual(["durduruldu", "onaya_hazir"]);
  const ceviz = a!.sorular.find((s) => s.soru_id === "soru-1")!;
  expect(ceviz.durum).toBe("durduruldu");
  expect([ceviz.denetim.sayilar.gecti, ceviz.denetim.islem.gecti, ceviz.denetim.cevap]).toEqual([true, false, { gecti: false, asil: "33", yeni: "63" }]);
});

test("durdurulmuş soru varken kâğıt onaylanmaz, onaysız kâğıt basılmaz", async () => {
  const a = (await uyarlanmis()).uyarlanmis_kagitlar[0]!;
  await expect(api.onayla(a.id)).rejects.toMatchObject({ durum: 409, kod: "DURDURULMUS_SORU_VAR" });
  await expect(api.baski(a.id)).rejects.toMatchObject({ durum: 409, kod: "KAGIT_ONAYSIZ" });
  const ceviz = a.sorular.find((s) => s.soru_id === "soru-1")!;
  expect((await api.soruAsliKullan(ceviz.id)).asli_kullanildi).toBe(true);
  await api.onayla(a.id);
  expect((await api.baski(a.id)).sorular[0]).toMatchObject({ degisti: false, cumleler: null });
});

test("onaylı kâğıtta düzeltme onayı düşürür; 'aldı' yazan düzeltme durdurulur", async () => {
  const b = (await uyarlanmis()).uyarlanmis_kagitlar[1]!;
  await api.onayla(b.id);
  const ceviz = b.sorular.find((s) => s.soru_id === "soru-1")!;
  const bozuk = await api.soruDuzelt(ceviz.id, { cumleler: ["Ali'nin 48 cevizi var.", "15 cevizi kardeşinden aldı.", "Kaç cevizi oldu?"] });
  expect([bozuk.durum, bozuk.elle_duzeltildi]).toEqual(["durduruldu", true]);
  await expect(api.baski(b.id)).rejects.toMatchObject({ kod: "KAGIT_ONAYSIZ" });
  expect((await api.soruYenidenUret(ceviz.id)).durum).toBe("gecti");
});

test("desteklenmeyen dosya geri çevrilir, Word kâğıdında sayfa yoktur", async () => {
  await expect(api.kagitYukle({ dosya: dosya("a.txt"), baslik: "x", sinif: 3 })).rejects.toMatchObject({ durum: 415, kod: "DOSYA_TURU" });
  expect((await api.kagitYukle({ dosya: dosya("a.DOCX"), baslik: "x", sinif: 3 })).sayfalar).toBeNull();
});
