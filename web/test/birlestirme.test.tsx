// @vitest-environment jsdom
// B4: dışarı giden veri paneli, kayıttan oynatma notu, geçici hatada yeniden deneme.
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { ApiHatasi } from "../src/api/hata";
import { sahteApi, sahteyiSifirla } from "../src/api/sahte/sunucu";
import { Karsilastir } from "../src/app/kagit/[id]/karsilastir/Karsilastir";
import { MetinOnayi } from "../src/app/kagit/[id]/metin/MetinOnayi";
import { Yazdir } from "../src/app/kagit/[id]/yazdir/Yazdir";
import YeniKagit from "../src/app/yeni/page";
import { GidenVeriPaneli, okunurHale } from "../src/arayuz/GidenVeriPaneli";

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

const llmYok = () => new ApiHatasi(502, "LLM_ULASILAMADI", "Yapay zekâ hizmetine ulaşılamadı.");
const BEKLE = { timeout: 8000 };
const YENIDEN = { name: "Yeniden dene" };

async function yukle() {
  const { kagit, sorular } = await sahteApi.kagitYukle({ dosya: new File(["x"], "k.png"), baslik: "Deneme", sinif: 3 });
  return { id: kagit.id, sorular };
}
async function uyarlanmis() {
  const { id, sorular } = await yukle();
  await sahteApi.sorulariOnayla(id, { sorular });
  await sahteApi.uyarla(id, ["ogr-a"]);
  while ((await sahteApi.kagit(id)).kagit.durum === "uyarlaniyor");
  return id;
}

test("giden veri paneli metni okunur gösterir, ham metni ve bayt sayısını saklamaz, Escape ile kapanır", async () => {
  const k = userEvent.setup();
  render(<GidenVeriPaneli />);
  const dugme = screen.getByRole("button", { name: "Dışarı giden veri" });
  expect(dugme.getAttribute("aria-expanded")).toBe("false");
  await k.click(dugme);
  const panel = await screen.findByRole("region", { name: "Dışarı giden veri" });
  const { kayitlar, toplam_bayt } = await sahteApi.gidenVeri();
  const ham = kayitlar[0]!.giden_metin;
  const { soru_metni } = JSON.parse(ham) as { soru_metni: string };
  expect(await within(panel).findByText(soru_metni)).toBeTruthy();
  expect(within(panel).getByText("Soru")).toBeTruthy();
  expect(within(panel).getByText("Cümle başına en fazla kelime").nextElementSibling?.textContent).toBe("10");
  expect(within(panel).queryByText("gorev", { exact: false, ignore: "pre" })).toBeNull();
  expect(within(panel).getByText(ham, { selector: "pre" })).toBeTruthy();
  expect(panel.textContent).toMatch(/Öğrenci adı\s*✓ Gönderilmedi/);
  expect(panel.textContent).toContain(`${toplam_bayt.toLocaleString("tr-TR")} bayt`);
  await k.keyboard("{Escape}");
  expect(screen.queryByRole("region")).toBeNull();
  expect(document.activeElement).toBe(dugme);
});

test("giden metin: her görev başlıklı alanlara çevrilir, çözülemeyen metin olduğu gibi kalır", () => {
  expect(okunurHale('{"gorev": "uyarlama", "soru_metni": "Hangisi?", "siklar": ["3", "5"], "ayarlar": {"max_kelime": 6}}\nÖnceki yanıtın denetimden geçmedi.')).toEqual([
    { ad: "Soru", deger: "Hangisi?" },
    { ad: "Şıklar", deger: "A) 3\nB) 5" },
    { ad: "Cümle başına en fazla kelime", deger: "6" },
    { ad: "Düzeltme notu", deger: "Önceki yanıtın denetimden geçmedi." },
  ]);
  expect(okunurHale('{"gorev": "islem_cikarma", "metin": "48 - 15"}')).toEqual([{ ad: "Metin", deger: "48 - 15" }]);
  expect(okunurHale('{"gorev": "uyari", "asil_metin": "Uzun.", "yeni_metin": "Kısa."}')).toEqual([
    { ad: "Asıl metin", deger: "Uzun." },
    { ad: "Sadeleştirilmiş metin", deger: "Kısa." },
  ]);
  expect(okunurHale("düz metin")).toBeNull();
  expect(okunurHale("[1, 2]")).toBeNull();
});

test("giden veri paneli: hiç gönderim yoksa ve istek düşerse bunu söyler", async () => {
  const k = userEvent.setup();
  vi.spyOn(sahteApi, "gidenVeri").mockRejectedValueOnce(llmYok()).mockResolvedValue({ toplam_bayt: 0, kayitlar: [] });
  render(<GidenVeriPaneli />);
  await k.click(screen.getByRole("button", { name: "Dışarı giden veri" }));
  await k.click(await screen.findByRole("button", YENIDEN));
  expect(await screen.findByText("Henüz dışarıya bir şey gönderilmedi.")).toBeTruthy();
});

test("sağlayıcı 'kayit' ise karşılaştırmada yazar, değilse yazmaz", async () => {
  const id = await uyarlanmis();
  const { unmount } = render(<Karsilastir kagitId={id} />);
  await screen.findByRole("button", { name: "Kâğıdı onayla" }, BEKLE);
  expect(screen.queryByText(/Kayıttan oynatılıyor/)).toBeNull();
  unmount();

  const asil = sahteApi.kagit;
  vi.spyOn(sahteApi, "kagit").mockImplementation(async (kagitId) => ({
    ...(await asil(kagitId)), uretim: { saglayici: "kayit", model: "x" },
  }));
  render(<Karsilastir kagitId={id} />);
  expect(await screen.findByText(/Kayıttan oynatılıyor/, undefined, BEKLE)).toBeTruthy();
});

test("yükleme bağlantı hatasında yeniden denenir", async () => {
  const k = userEvent.setup();
  vi.spyOn(sahteApi, "kagitYukle").mockRejectedValueOnce(new ApiHatasi(0, "BAGLANTI_YOK", "Sunucuya ulaşılamadı."));
  render(<YeniKagit />);
  await k.upload(screen.getByLabelText("Fotoğraf çek"), new File(["x"], "k.jpg", { type: "image/jpeg" }));
  await k.click(await screen.findByRole("checkbox", { name: /Öğrenci A/ }));
  await k.click(screen.getByRole("button", { name: "Metni oku" }));
  await k.click(await screen.findByRole("button", YENIDEN));
  await vi.waitFor(() => expect(push).toHaveBeenCalledOnce(), BEKLE);
});

test("metin onayında model hatası yeniden denenir", async () => {
  const k = userEvent.setup();
  const { id } = await yukle();
  vi.spyOn(sahteApi, "uyarla").mockRejectedValueOnce(llmYok());
  render(<MetinOnayi kagitId={id} ogrenciIdleri={["ogr-a"]} />);
  await k.click(await screen.findByRole("button", { name: "Metni onayla" }, BEKLE));
  await k.click(await screen.findByRole("button", YENIDEN, BEKLE));
  await vi.waitFor(() => expect(push).toHaveBeenCalledOnce(), BEKLE);
});

test("elle düzeltme model hatasında kutudaki son metinle yeniden denenir", async () => {
  const k = userEvent.setup();
  const id = await uyarlanmis();
  const duzelt = vi.spyOn(sahteApi, "soruDuzelt").mockRejectedValueOnce(llmYok());
  render(<Karsilastir kagitId={id} />);
  await k.click((await screen.findAllByRole("button", { name: "Düzelt" }, BEKLE))[0]!);
  const kutu = screen.getByLabelText("Her satıra bir cümle yazın.");
  await k.clear(kutu);
  await k.type(kutu, "İlk deneme.");
  await k.click(screen.getByRole("button", { name: "Kaydet ve denetle" }));
  const yeniden = await screen.findByRole("button", YENIDEN);
  await k.clear(kutu);
  await k.type(kutu, "İkinci deneme.");
  await k.click(yeniden);
  await vi.waitFor(() => expect(screen.queryByRole("button", { name: "Kaydet ve denetle" })).toBeNull(), BEKLE);
  expect(duzelt.mock.calls.at(-1)![1]).toEqual({ cumleler: ["İkinci deneme."] });
});

test("kural hatasında (409) yeniden dene düğmesi çıkmaz", async () => {
  const k = userEvent.setup();
  const id = await uyarlanmis();
  // Sahte veride ilk kâğıtta durdurulmuş soru gelir; onay düğmesi açılsın diye asıl soru kullanılır.
  for (const s of (await sahteApi.kagit(id)).uyarlanmis_kagitlar[0]!.sorular)
    if (s.durum === "durduruldu") await sahteApi.soruAsliKullan(s.id);
  vi.spyOn(sahteApi, "onayla").mockRejectedValueOnce(new ApiHatasi(409, "DURDURULMUS_SORU_VAR", "Durdurulan 1 soru var."));
  render(<Karsilastir kagitId={id} />);
  await k.click(await screen.findByRole("button", { name: "Kâğıdı onayla" }, BEKLE));
  expect((await screen.findByRole("alert")).textContent).toContain("Durdurulan 1 soru var.");
  expect(screen.queryByRole("button", YENIDEN)).toBeNull();
});

test("yazdır: /baski 409 dönerse nedenini gösterir", async () => {
  const mesaj = "Kâğıt onaylanmadan basılamaz. Önce kâğıdı onaylayın.";
  vi.spyOn(sahteApi, "baski").mockRejectedValue(new ApiHatasi(409, "KAGIT_ONAYSIZ", mesaj));
  render(<Yazdir kagitId="kagit-001" />);
  expect((await screen.findByRole("alert", undefined, BEKLE)).textContent).toContain(mesaj);
});

// Arka uç şıkları harfiyle gönderir (girdi/sorular.py, siklari_ayir): arayüz ikinci bir harf eklemez.
test("şıklar geldiği gibi yazılır, harf iki kez görünmez", async () => {
  const id = await uyarlanmis();
  const asil = sahteApi.kagit;
  vi.spyOn(sahteApi, "kagit").mockImplementation(async (kagitId) => {
    const sonuc = await asil(kagitId);
    return { ...sonuc, sorular: sonuc.sorular.map((s) => ({ ...s, siklar: ["A) 25", "B) 27"] })) };
  });
  for (const ekran of [<Karsilastir key="k" kagitId={id} />, <MetinOnayi key="m" kagitId={id} ogrenciIdleri={["ogr-a"]} />]) {
    const { container, unmount } = render(ekran);
    expect((await screen.findAllByText("A) 25", undefined, BEKLE)).length).toBeGreaterThan(0);
    expect(container.textContent).not.toContain("A) A)");
    unmount();
  }
});
