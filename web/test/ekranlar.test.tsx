// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { globSync, readFileSync } from "node:fs";
import path from "node:path";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { sahteApi, sahteyiSifirla } from "../src/api/sahte/sunucu";
import { Karsilastir } from "../src/app/kagit/[id]/karsilastir/Karsilastir";
import { MetinOnayi } from "../src/app/kagit/[id]/metin/MetinOnayi";
import YeniKagit from "../src/app/yeni/page";

const push = vi.fn<(adres: string) => void>();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

beforeEach(() => {
  vi.stubEnv("NEXT_PUBLIC_SAHTE_VERI", "1");
  vi.stubGlobal("fetch", async () => new Response(new Uint8Array([1])));
  URL.createObjectURL = () => "blob:sayfa";
  URL.revokeObjectURL = () => undefined;
  Element.prototype.scrollIntoView = () => undefined;
  sahteyiSifirla();
  push.mockClear();
});
afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const BEKLE = { timeout: 8000 };
const onayDugmesi = () => screen.findByRole<HTMLButtonElement>("button", { name: "Kâğıdı onayla" }, BEKLE);

async function uyarlanmisKagit() {
  const { kagit, sorular } = await sahteApi.kagitYukle({ dosya: new File(["x"], "k.png"), baslik: "Deneme", sinif: 3 });
  await sahteApi.sorulariOnayla(kagit.id, { sorular });
  await sahteApi.uyarla(kagit.id, ["ogr-a", "ogr-b"]);
  while ((await sahteApi.kagit(kagit.id)).kagit.durum === "uyarlaniyor");
  return kagit.id;
}

test("dosya sürüklenip bırakılır; desteklenmeyen tür alınmaz", async () => {
  render(<YeniKagit />);
  const alan = await screen.findByRole("region", { name: "Kâğıt dosyası" });
  const birak = (ad: string) => fireEvent.drop(alan, { dataTransfer: { types: ["Files"], files: [new File(["x"], ad)] } });
  birak("notlar.txt");
  expect(screen.getByRole("alert").textContent).toContain("Yalnızca JPG, PNG, WebP, PDF veya Word");
  expect(screen.queryByText("Seçildi")).toBeNull();
  // Alanın dışına, örneğin başlığa bırakılan dosya da alınır.
  const baslik = screen.getByRole("heading", { name: "Kâğıt yükle" });
  expect(fireEvent.drop(baslik, { dataTransfer: { types: ["Files"], files: [] } })).toBe(false);
  birak("kagit.PNG");
  expect(screen.getByText("kagit.PNG")).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
});

test("yükle, metni onayla, karşılaştır, onayla akışı tıklanarak biter", async () => {
  const k = userEvent.setup();
  render(<YeniKagit />);
  await k.click(await screen.findByRole("button", { name: "Metni oku" }));
  expect(screen.getByRole("alert").textContent).toContain("fotoğrafını çekin");

  const kamera = screen.getByLabelText<HTMLInputElement>("Fotoğraf çek");
  expect([kamera.type, kamera.getAttribute("capture")]).toEqual(["file", "environment"]);
  // Diğer her şey tek alandan seçilir: kamera zorlanmaz.
  const alan = screen.getByLabelText<HTMLInputElement>(/sürükleyin/);
  expect([alan.accept, alan.getAttribute("capture")]).toEqual([".pdf,.docx,.jpg,.jpeg,.png,.webp", null]);
  await k.upload(kamera, new File(["x"], "kagit.jpg", { type: "image/jpeg" }));
  await k.click(await screen.findByRole("checkbox", { name: /Öğrenci A/ }));
  await k.click(screen.getByRole("checkbox", { name: /Öğrenci B/ }));
  expect(screen.getByLabelText<HTMLSelectElement>("Sınıf").value).toBe("3");
  await k.click(screen.getByRole("button", { name: "Metni oku" }));
  await waitFor(() => expect(push).toHaveBeenCalledOnce());
  const metinAdresi = new URL(push.mock.calls[0]![0], "http://ornek.test");
  expect(metinAdresi.search).toBe("?ogrenci=ogr-a&ogrenci=ogr-b");
  const kagitId = metinAdresi.pathname.split("/")[2]!;
  cleanup();

  const onayla = vi.spyOn(sahteApi, "sorulariOnayla");
  render(<MetinOnayi kagitId={kagitId} ogrenciIdleri={metinAdresi.searchParams.getAll("ogrenci")} />);
  await screen.findByText(/5 soru bulundu, gerisi olduğu gibi kalacak/);
  expect(screen.getByText("Dışarıya yalnızca bu metin gidecek")).toBeTruthy();
  expect(screen.queryByText("Hangi öğrenciler için?")).toBeNull();
  expect(await screen.findByRole("button", { name: /^1\. soruya git/ })).toBeTruthy();
  const ilk = screen.getByLabelText<HTMLTextAreaElement>("Soru 1");
  expect([...ilk.parentElement!.querySelectorAll("mark")].map((m) => m.textContent)).toEqual(["48", "15"]);
  await k.type(ilk, " Ek.");
  await k.click(screen.getAllByRole("switch", { name: "Bu soruyu değiştirme" })[1]!);
  await k.click(screen.getByRole("button", { name: "Metni onayla" }));
  await waitFor(() => expect(push).toHaveBeenLastCalledWith(`/kagit/${kagitId}/karsilastir`));
  const gonderilen = onayla.mock.calls[0]![1].sorular;
  expect(gonderilen[0]!.asil_metin).toMatch(/48.*15.* Ek\.$/);
  expect(gonderilen[1]!.atla).toBe(true);
  expect(Object.keys(gonderilen[0]!)).toEqual(["id", "asil_metin", "atla"]);
  cleanup();

  render(<Karsilastir kagitId={kagitId} />);
  await screen.findByText(/Sorular uyarlanıyor: 0/);
  const durdurulan = await screen.findByRole("group", { name: "Durdurma gerekçesi" }, BEKLE);
  expect((await onayDugmesi()).disabled).toBe(true);
  const soru = durdurulan.closest("article")!;
  await k.click(within(soru).getByRole("button", { name: "Yeniden üret" }));
  await waitFor(async () => expect((await onayDugmesi()).disabled).toBe(false), BEKLE);
  await k.click(await onayDugmesi());
  expect(await screen.findByRole("link", { name: "Yazdırmaya geç" })).toBeTruthy();

  await k.click(await screen.findByRole("tab", { name: /Öğrenci B/ }, BEKLE));
  await k.click(await onayDugmesi());
  await waitFor(() => expect(screen.getAllByRole("tab").every((t) => t.textContent!.includes("✓ onaylandı"))).toBe(true));
});

test("durdurulan cevizde 33 ve 63 görünür, onay kapalıdır, zorla geçirme yoktur", async () => {
  const k = userEvent.setup();
  render(<Karsilastir kagitId={await uyarlanmisKagit()} />);
  const gerekce = await screen.findByRole("group", { name: "Durdurma gerekçesi" });
  expect([...gerekce.querySelectorAll("dd")].map((d) => d.textContent)).toEqual(["48 - 15 = 33", "48 + 15 = 63"]);
  expect((await onayDugmesi()).disabled).toBe(true);
  const soru = within(gerekce.closest("article")!);
  expect(soru.getAllByRole("button").map((d) => d.textContent)).toEqual(["Düzelt", "Yeniden üret", "Asıl soruyu kullan"]);
  expect(document.body.textContent).not.toMatch(/yine de|zorla|doğru|kesin|disleksi/i);

  // Düzeltme ekranda kabul edilmez: kararı sunucu verir.
  await k.click(soru.getByRole("button", { name: "Düzelt" }));
  const alan = soru.getByLabelText("Her satıra bir cümle yazın.");
  await k.clear(alan);
  await k.type(alan, "Ali'nin 48 cevizi var.{Enter}15 cevizi kardeşinden aldı.{Enter}Kaç cevizi oldu?");
  await k.click(soru.getByRole("button", { name: "Kaydet ve denetle" }));
  await waitFor(() => expect(soru.queryByRole("button", { name: "Kaydet ve denetle" })).toBeNull());
  expect((await onayDugmesi()).disabled).toBe(true);

  await k.click(soru.getByRole("button", { name: "Asıl soruyu kullan" }));
  await waitFor(async () => expect((await onayDugmesi()).disabled).toBe(false));
});

test("öğrenci sekmeleri ok tuşuyla gezilir, uyarı notu kâğıdı durdurmaz", async () => {
  const k = userEvent.setup();
  render(<Karsilastir kagitId={await uyarlanmisKagit()} />);
  await k.click(await screen.findByRole("tab", { name: /Öğrenci A/ }));
  await k.keyboard("{ArrowRight}");
  expect(screen.getByRole("tab", { selected: true }).textContent).toContain("Öğrenci B");
  expect(screen.getByText("Bu not kâğıdı durdurmaz.")).toBeTruthy();
  expect((await onayDugmesi()).disabled).toBe(false);
});

test("Word kâğıdında yalnızca metin vardır, öğrenci seçilmediyse sorulur", async () => {
  const { kagit } = await sahteApi.kagitYukle({ dosya: new File(["x"], "k.docx"), baslik: "Word", sinif: 4 });
  const k = userEvent.setup();
  render(<MetinOnayi kagitId={kagit.id} ogrenciIdleri={[]} />);
  await screen.findByText("Hangi öğrenciler için?");
  expect(screen.queryByRole("region", { name: "Özgün kâğıt" })).toBeNull();
  await k.click(screen.getByRole("button", { name: "Metni onayla" }));
  expect(screen.getByRole("alert").textContent).toContain("En az bir öğrenci");
  expect(push).not.toHaveBeenCalled();
});

test("sunucu hatası ekranda yazar ve yeniden denenir", async () => {
  const k = userEvent.setup();
  vi.spyOn(sahteApi, "kagit").mockRejectedValueOnce(new Error("Sunucuya ulaşılamadı."));
  render(<Karsilastir kagitId="kagit-001" />);
  expect((await screen.findByRole("alert")).textContent).toContain("Sunucuya ulaşılamadı.");
  await k.click(screen.getByRole("button", { name: "Yeniden dene" }));
  expect(await screen.findByText(/^Karışık Problemler · /)).toBeTruthy();
});

test("arayüz kaynaklarında tanı adı geçmez", () => {
  const kok = path.resolve(import.meta.dirname, "../src");
  const dosyalar = globSync("**/*.{ts,tsx,json,css}", { cwd: kok });
  expect(dosyalar.length).toBeGreaterThan(15);
  expect(dosyalar.filter((d) => /disleksi|yine de geçir/i.test(readFileSync(path.join(kok, d), "utf8")))).toEqual([]);
});
