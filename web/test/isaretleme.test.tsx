// @vitest-environment jsdom
// B5: soru işaretleme ve ayar önerisi (FR-50 … FR-53).
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { ApiHatasi } from "../src/api/hata";
import { sahteApi, sahteyiSifirla } from "../src/api/sahte/sunucu";
import { Isaretle } from "../src/app/kagit/[id]/isaretle/Isaretle";
import { OgrenciDetayi } from "../src/app/ogrenciler/[id]/OgrenciDetayi";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn(), replace: vi.fn() }) }));

beforeEach(() => {
  vi.stubEnv("NEXT_PUBLIC_SAHTE_VERI", "1");
  sahteyiSifirla();
});
afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

const BEKLE = { timeout: 8000 };
const AL = { name: "Öneri al" };

/** Bir sorusu değiştirilmeyen, ilk öğrencisi onaylanmış bir kâğıt. */
async function onayliKagit() {
  const { kagit, sorular } = await sahteApi.kagitYukle({ dosya: new File(["x"], "k.png"), baslik: "Deneme", sinif: 3 });
  await sahteApi.sorulariOnayla(kagit.id, { sorular: sorular.map((s, i) => ({ ...s, atla: i === 1 })) });
  await sahteApi.uyarla(kagit.id, ["ogr-a", "ogr-b"]);
  while ((await sahteApi.kagit(kagit.id)).kagit.durum === "uyarlaniyor");
  const uk = (await sahteApi.kagit(kagit.id)).uyarlanmis_kagitlar[0]!;
  for (const s of uk.sorular) if (s.durum === "durduruldu") await sahteApi.soruAsliKullan(s.id);
  await sahteApi.onayla(uk.id);
  return { id: kagit.id, uk, atlanan: sorular[1]!, sorular };
}

/** Her soruyu sırayla işaretler; `bos` verilen sıradakiler "Boş" olur. */
async function isaretle(k: ReturnType<typeof userEvent.setup>, bos: number[] = []) {
  const gruplar = await screen.findAllByRole("group", undefined, BEKLE);
  for (const [i, grup] of gruplar.entries())
    await k.click(within(grup).getByRole("radio", { name: bos.includes(i) ? "Boş" : "Doğru" }));
  return gruplar.length;
}

test("işaretlenmemiş soru varken öneri istenemez; değiştirilmeyen soru listelenmez", async () => {
  const k = userEvent.setup();
  const { id, uk, sorular } = await onayliKagit();
  render(<Isaretle kagitId={id} />);
  const gruplar = await screen.findAllByRole("group", undefined, BEKLE);
  expect(gruplar).toHaveLength(sorular.length - 1);
  expect(gruplar).toHaveLength(uk.sorular.length);
  const dugme = screen.getByRole<HTMLButtonElement>("button", AL);
  for (const grup of gruplar.slice(1)) await k.click(within(grup).getByRole("radio", { name: "Doğru" }));
  expect(dugme.disabled).toBe(true);
  await k.click(within(gruplar[0]!).getByRole("radio", { name: "Yanlış" }));
  expect(dugme.disabled).toBe(false);
  // Onaylanmamış kâğıt seçilemez.
  expect(screen.getByRole<HTMLOptionElement>("option", { name: /onaylanmadı/ }).disabled).toBe(true);
  expect(document.body.textContent).not.toMatch(/okuyamıyor|disleksi/i);
});

test("boş soru → öneri → kabul: öğrencinin ayarı değişmiş görünür", async () => {
  const k = userEvent.setup();
  const { id, uk } = await onayliKagit();
  const al = vi.spyOn(sahteApi, "oneriAl");
  const { unmount } = render(<Isaretle kagitId={id} />);
  const adet = await isaretle(k, [0, 1]);
  await k.click(screen.getByRole("button", AL));
  expect((await screen.findByRole("status", { name: "Öneri" })).textContent).toContain("en fazla 8 kelime");
  expect(al.mock.calls[0]![1].isaretler).toHaveLength(adet);
  expect((await sahteApi.ogrenci(uk.ogrenci_id)).ayarlar.max_kelime).toBe(10);
  await k.click(screen.getByRole("button", { name: "Kabul et" }));
  expect((await screen.findByRole("status", { name: "Karar" })).textContent).toContain("Ayar değişti");
  unmount();

  render(<OgrenciDetayi ogrenciId={uk.ogrenci_id} />);
  expect((await screen.findByRole<HTMLInputElement>("radio", { name: "8" }, BEKLE)).checked).toBe(true);
});

test("ret ayarı değiştirmez", async () => {
  const k = userEvent.setup();
  const { id, uk } = await onayliKagit();
  render(<Isaretle kagitId={id} />);
  await isaretle(k, [0]);
  await k.click(screen.getByRole("button", AL));
  await k.click(await screen.findByRole("button", { name: "Reddet" }));
  expect((await screen.findByRole("status", { name: "Karar" })).textContent).toContain("Ayar değişmedi");
  expect((await sahteApi.ogrenci(uk.ogrenci_id)).ayarlar.max_kelime).toBe(10);
});

test("öneri yoksa mesaj görünür ve işaretler karar ucuyla silinir", async () => {
  const k = userEvent.setup();
  const { id, uk } = await onayliKagit();
  const karar = vi.spyOn(sahteApi, "oneriKarari");
  render(<Isaretle kagitId={id} />);
  await isaretle(k);
  await k.click(screen.getByRole("button", AL));
  expect((await screen.findByRole("status", { name: "Öneri" })).textContent).toContain("önerilmiyor");
  await k.click(screen.getByRole("button", { name: "Tamam, işaretleri sil" }));
  await screen.findByRole("status", { name: "Karar" });
  expect(karar).toHaveBeenCalledWith(uk.id, false);
});

test("bağlantı hatasında yeniden denenir", async () => {
  const k = userEvent.setup();
  const { id } = await onayliKagit();
  vi.spyOn(sahteApi, "oneriAl").mockRejectedValueOnce(new ApiHatasi(0, "BAGLANTI_YOK", "Sunucuya ulaşılamadı."));
  render(<Isaretle kagitId={id} />);
  await isaretle(k, [0]);
  await k.click(screen.getByRole("button", AL));
  await k.click(await screen.findByRole("button", { name: "Yeniden dene" }));
  await screen.findByRole("status", { name: "Öneri" });
});
