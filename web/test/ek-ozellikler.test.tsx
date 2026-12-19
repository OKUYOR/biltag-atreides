// @vitest-environment jsdom
// B7: geri al, klavye ile gezinme, canlı önizleme farkı ve kâğıt kaydırıcısı.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { sahteApi, sahteyiSifirla } from "../src/api/sahte/sunucu";
import { Karsilastir } from "../src/app/kagit/[id]/karsilastir/Karsilastir";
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

async function kagit() {
  const { kagit, sorular } = await sahteApi.kagitYukle({ dosya: new File(["x"], "k.png"), baslik: "Deneme", sinif: 3 });
  await sahteApi.sorulariOnayla(kagit.id, { sorular });
  await sahteApi.uyarla(kagit.id, ["ogr-a"]);
  while ((await sahteApi.kagit(kagit.id)).kagit.durum === "uyarlaniyor");
  return kagit.id;
}

test("klavyeyle soru değişir, Enter düzeltir, Ctrl+Z son geçerli metne döner", async () => {
  const k = userEvent.setup();
  const id = await kagit();
  render(<Karsilastir kagitId={id} />);
  const sorular = await waitFor(() => {
    const l = document.querySelectorAll<HTMLElement>("[data-soru]");
    expect(l.length).toBeGreaterThan(1);
    return l;
  }, BEKLE);
  sorular[0]!.focus();
  await k.keyboard("?");
  expect(screen.getByLabelText("Kısayollar")).toBeTruthy();
  await k.keyboard("{ArrowDown}");
  expect(document.activeElement).toBe(sorular[1]);
  await k.keyboard("{ArrowUp}");

  // Geçmiş boşken geri al yoktur.
  expect(screen.queryByRole("button", { name: "Geri al" })).toBeNull();
  const ilk = within(sorular[0]!);
  const once = (await sahteApi.kagit(id)).uyarlanmis_kagitlar[0]!.sorular[0]!;
  // Durdurulan hâlden düzeltmek geçmişe yazılmaz.
  if (once.durum === "durduruldu") await k.click(ilk.getByRole("button", { name: "Asıl soruyu kullan" }));
  expect(screen.queryByRole("button", { name: "Geri al" })).toBeNull();

  sorular[1]!.focus();
  const eski = (await sahteApi.kagit(id)).uyarlanmis_kagitlar[0]!.sorular[1]!;
  expect(eski.durum).not.toBe("durduruldu");
  await k.keyboard("{Enter}");
  const alan = await within(sorular[1]!).findByLabelText("Her satıra bir cümle yazın.");
  expect(document.activeElement).toBe(alan);
  await k.clear(alan);
  await k.type(alan, "Deneme cümlesi 5.");
  await k.click(within(sorular[1]!).getByRole("button", { name: "Kaydet ve denetle" }));
  await screen.findByRole("button", { name: "Geri al" });
  sorular[1]!.focus();
  await k.keyboard("{Control>}z{/Control}");
  await waitFor(async () =>
    expect((await sahteApi.kagit(id)).uyarlanmis_kagitlar[0]!.sorular[1]!.cumleler).toEqual(eski.cumleler));
  await waitFor(() => expect(screen.queryByRole("button", { name: "Geri al" })).toBeNull());
});

test("öğrenci ayarında kaydedilmemiş değişiklik yazıyla söylenir", async () => {
  const k = userEvent.setup();
  render(<OgrenciDetayi ogrenciId="ogr-a" />);
  await k.click(await screen.findByRole("radio", { name: "16" }, BEKLE));
  expect(screen.getByText(/Kaydedilmemiş değişiklik: Punto 14 → 16/)).toBeTruthy();
  fireEvent.click(screen.getByRole("radio", { name: "14" }));
  expect(screen.queryByText(/Kaydedilmemiş değişiklik/)).toBeNull();
});
