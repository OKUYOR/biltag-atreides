import { afterEach, expect, test, vi } from "vitest";
import { ApiHatasi } from "../src/api/hata";
import { apiAl, gercekApi } from "../src/api/istemci";
import { sahteApi } from "../src/api/sahte/sunucu";

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

test("NEXT_PUBLIC_SAHTE_VERI=1 iken sahte, değilken gerçek API", async () => {
  vi.stubEnv("NEXT_PUBLIC_SAHTE_VERI", "1");
  expect(await apiAl()).toBe(sahteApi);
  vi.stubEnv("NEXT_PUBLIC_SAHTE_VERI", "");
  expect(await apiAl()).toBe(gercekApi);
});

test("sahte veride en az 5 soru, 2 öğrenci ve gereken özel durumlar var", async () => {
  const { ogrenciler } = await sahteApi.ogrenciler();
  expect(ogrenciler).toHaveLength(2);
  const { kagitlar } = await sahteApi.kagitlar();
  expect(kagitlar.map((k) => k.olusturma)).toEqual(kagitlar.map((k) => k.olusturma).toSorted().toReversed());
  const sonuclar = await Promise.all(kagitlar.map((k) => sahteApi.kagit(k.id)));
  expect(sonuclar.flatMap((s) => s.sorular).length).toBeGreaterThanOrEqual(5);
  expect(sonuclar.some((s) => s.sayfalar === null && s.kagit.kaynak === "docx")).toBe(true);
  for (const s of sonuclar) {
    for (const soru of s.sorular.filter((x) => x.atla)) {
      expect([soru.asil_islem, soru.asil_cevap]).toEqual([null, null]);
      expect(s.uyarlanmis_kagitlar.flatMap((u) => u.sorular).some((u) => u.soru_id === soru.id)).toBe(false);
    }
    // Sahte uyarlamalar sayıları değiştirmez ve öğrencinin kelime sınırına uyar.
    for (const u of s.uyarlanmis_kagitlar.flatMap((x) => x.sorular)) {
      expect(u.denetim.sayilar.yeni.toSorted(), u.id).toEqual(u.denetim.sayilar.asil.toSorted());
      if (!u.asli_kullanildi) expect(u.denetim.cumle_uzunlugu.gecti, u.id).toBe(true);
    }
  }
  const baski = await sahteApi.baski("uk-kagit-001-1");
  expect(baski.sorular.map((s) => s.degisti)).toEqual([true, true, false, false, true]);
  expect(baski.sorular.every((s) => s.degisti === (s.cumleler !== null))).toBe(true);
  expect(JSON.stringify(baski)).not.toContain("Öğrenci");
});

test("sahte veri çağıran tarafından bozulamaz", async () => {
  (await sahteApi.kagit("kagit-001")).sorular.length = 0;
  expect((await sahteApi.kagit("kagit-001")).sorular).toHaveLength(5);
});

test("gerçek istemci yalnızca kendi adresindeki /api/v1 yoluna gider", async () => {
  const fetch = vi.fn(async (_adres: string, _ayar: RequestInit) => Response.json({}));
  vi.stubGlobal("fetch", fetch);
  await gercekApi.kagit("a/b");
  await gercekApi.uyarla("k1", ["ogr-a"]);
  await gercekApi.kagitYukle({ dosya: new File(["x"], "k.png"), baslik: "Deneme", sinif: 3 });
  expect(fetch.mock.calls.map((c) => c[0])).toEqual(["/api/v1/kagitlar/a%2Fb", "/api/v1/kagitlar/k1/uyarla", "/api/v1/kagitlar"]);
  expect(fetch.mock.calls[1]![1].body).toBe('{"ogrenci_idleri":["ogr-a"]}');
  const form = fetch.mock.calls[2]![1].body as FormData;
  expect([...form.keys()]).toEqual(["dosya", "baslik", "sinif"]);
});

test("hatalar sözleşmedeki kod ve mesajla gelir", async () => {
  vi.stubGlobal("fetch", async () =>
    Response.json({ hata: { kod: "KAGIT_ONAYSIZ", mesaj: "Önce kâğıdı onaylayın." } }, { status: 409 }));
  await expect(gercekApi.baski("uk")).rejects.toMatchObject({ durum: 409, kod: "KAGIT_ONAYSIZ", message: "Önce kâğıdı onaylayın." });
  vi.stubGlobal("fetch", async () => new Response("<html>", { status: 500 }));
  await expect(gercekApi.baski("uk")).rejects.toBeInstanceOf(ApiHatasi);
  vi.stubGlobal("fetch", async () => { throw new TypeError("ağ"); });
  await expect(gercekApi.baski("uk")).rejects.toMatchObject({ kod: "BAGLANTI_YOK" });
});
