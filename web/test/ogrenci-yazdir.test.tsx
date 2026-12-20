// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { ApiHatasi } from "../src/api/hata";
import { gercekApi } from "../src/api/istemci";
import { sahteApi, sahteyiSifirla } from "../src/api/sahte/sunucu";
import Giris from "../src/app/giris/page";
import { Yazdir } from "../src/app/kagit/[id]/yazdir/Yazdir";
import { OgrenciDetayi } from "../src/app/ogrenciler/[id]/OgrenciDetayi";
import Ogrenciler from "../src/app/ogrenciler/page";
import AnaSayfa from "../src/app/page";
import { Cerceve } from "../src/arayuz/Cerceve";
import { renderAsync } from "docx-preview";
import { dosyaIndir, pdfGoster } from "../src/arayuz/dosyaIndir";
import { kagitlariHazirla, pdfYap } from "../src/kagit/indir";

const git = vi.hoisted(() => ({ yol: "/", push: vi.fn<(a: string) => void>(), replace: vi.fn<(a: string) => void>() }));
vi.mock("next/navigation", () => ({ useRouter: () => git, usePathname: () => git.yol }));
vi.mock("../src/arayuz/dosyaIndir", () => ({ dosyaIndir: vi.fn(), pdfGoster: vi.fn() }));
// PDF ve görüntü kırpma gerçek tarayıcı ister; kendi testleri pdf.test.ts ve gorunum.test.ts içindedir.
// Gerçek çizim tarayıcıda denenir; jsdom sayfa ölçüsü bilmez.
vi.mock("docx-preview", () => ({ renderAsync: vi.fn(async () => undefined) }));
vi.mock("../src/kagit/indir", () => ({
  kagitlariHazirla: vi.fn(async (_api: unknown, { idler }: { idler: string[] }) =>
    idler.map((id) => ({ id, isaret_no: Number(id.at(-1)), yazi_tipi: "arial", renkli_hece: false, sayfalar: [{ genislik_mm: 210, yukseklik_mm: 297, ogeler: [], isaret: { x_mm: 190, y_mm: 285 } }] }))),
  pdfYap: vi.fn(async (kagitlar: { isaret_no: number }[]) => ({ blob: new Blob(), ad: `kagit-${kagitlar.map((k) => k.isaret_no).join("-")}.pdf` })),
}));

beforeEach(() => {
  vi.stubEnv("NEXT_PUBLIC_SAHTE_VERI", "1");
  vi.stubGlobal("fetch", async () => new Response(new Uint8Array([1])));
  URL.createObjectURL = () => "blob:x";
  URL.revokeObjectURL = () => undefined;
  git.yol = "/";
  sahteyiSifirla();
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.clearAllMocks();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

/** Fareyle basılı tutar; 1,5 sn sonra işlem olur. */
async function basiliTut(k: ReturnType<typeof userEvent.setup>, dugme: Element, sonra: () => void) {
  await k.pointer({ keys: "[MouseLeft>]", target: dugme });
  await waitFor(sonra, { timeout: 3000 });
}

const uyari = async () => (await screen.findByRole("alert")).textContent;

test("giriş yoksa giriş ekranına gidilir, girişten sonra sayfa açılır, çıkış kapatır", async () => {
  const k = userEvent.setup();
  const ekran = () => <Cerceve>{git.yol === "/giris" ? <Giris /> : <p>gizli sayfa</p>}</Cerceve>;
  const { rerender } = render(ekran());
  await waitFor(() => expect(git.replace).toHaveBeenLastCalledWith("/giris"));
  expect(screen.queryByText("gizli sayfa")).toBeNull();

  git.yol = "/giris";
  rerender(ekran());
  await k.click(await screen.findByRole("button", { name: "Giriş yap" }));
  expect(await uyari()).toContain("Bütün alanları doldurun.");
  await k.click(screen.getByRole("button", { name: "Yeni hesap oluştur" }));
  await k.type(screen.getByLabelText("Adınız"), "Deneme Öğretmeni");
  await k.type(screen.getByLabelText("E-posta"), "deneme@ornek.test");
  await k.type(screen.getByLabelText(/^Parola/), "kisa");
  await k.click(screen.getByRole("button", { name: "Kayıt ol" }));
  expect(await uyari()).toContain("en az 8 karakter");
  await k.type(screen.getByLabelText(/^Parola/), "-degil-artik");
  await k.click(screen.getByRole("button", { name: "Kayıt ol" }));
  await waitFor(() => expect(git.replace).toHaveBeenLastCalledWith("/"));

  git.yol = "/";
  rerender(ekran());
  expect(await screen.findByText("gizli sayfa")).toBeTruthy();
  // Öğretmenin adı ve çıkış, Görünüm menüsündedir.
  await k.click(screen.getByRole("button", { name: "Görünüm" }));
  expect(screen.getByText("Deneme Öğretmeni")).toBeTruthy();
  expect(JSON.stringify({ ...sessionStorage })).not.toContain("artik");
  await k.click(screen.getByRole("button", { name: "Çıkış" }));
  await waitFor(() => expect(screen.queryByText("gizli sayfa")).toBeNull());
  expect(git.replace).toHaveBeenLastCalledWith("/giris");
});

test("oturum ortada biterse giriş ekranına dönülür", async () => {
  await sahteApi.giris({ eposta: "a@ornek.test", parola: "x" });
  render(<Cerceve><p>gizli sayfa</p></Cerceve>);
  await screen.findByText("gizli sayfa");
  vi.stubGlobal("fetch", async () => Response.json({ hata: { kod: "GIRIS_GEREKLI", mesaj: "Önce giriş yapın." } }, { status: 401 }));
  await expect(gercekApi.kagitlar()).rejects.toMatchObject({ durum: 401 });
  await waitFor(() => expect(git.replace).toHaveBeenLastCalledWith("/giris"));
  expect(screen.queryByText("gizli sayfa")).toBeNull();
});

test("öğrenci eklenir, ayarları seçilir; görünümü bozan ayar uyarır; tanı sorulmaz", async () => {
  const k = userEvent.setup();
  render(<Ogrenciler />);
  await screen.findByRole("link", { name: /Öğrenci A/ });
  await k.click(screen.getByRole("button", { name: "Ekle" }));
  expect(await uyari()).toContain("sınıfını seçin");
  await k.type(screen.getByLabelText("Ad"), "Öğrenci C");
  await k.selectOptions(screen.getByLabelText("Sınıf"), "4");
  await k.click(screen.getByRole("button", { name: "Ekle" }));
  await waitFor(() => expect(git.push).toHaveBeenCalledOnce());
  const id = git.push.mock.calls[0]![0].split("/").at(-1)!;
  cleanup();

  render(<OgrenciDetayi ogrenciId={id} />);
  await screen.findByRole("heading", { name: "Öğrenci C" });
  const secili = () => screen.getAllByRole<HTMLInputElement>("radio").filter((r) => r.checked).map((r) => `${r.name}: ${r.labels![0]!.textContent}`);
  expect(secili()).toEqual(["Cümlede en fazla kelime: 10", "Yazı tipi: Arial", "Punto: 14", "Satır aralığı: 1,5"]);
  expect(screen.getAllByRole("switch").map((a) => `${a.getAttribute("aria-label")}: ${a.getAttribute("aria-checked")}`))
    .toEqual(["Harf ve kelime aralığı: false", "Cümleler arası boşluk: false", "Sayıları kalın yaz: false", "Renkli hece: false", "OpenDyslexic yazı tipi: false"]);
  expect(document.body.textContent).not.toMatch(/disleksi|tanı/i);

  const UYARI = /Bu kâğıt sınıfınkinden farklı görünecek/;
  await k.click(screen.getByRole("radio", { name: "6" }));
  expect(screen.queryByText(UYARI)).toBeNull();
  await k.click(screen.getByRole("radio", { name: "16" }));
  expect(screen.getByText(UYARI)).toBeTruthy();
  await k.click(screen.getByRole("button", { name: "Kaydet" }));
  await screen.findByText("Ayarlar kaydedildi.");
  expect((await sahteApi.ogrenci(id)).ayarlar).toMatchObject({ max_kelime: 6, punto: 16, satir_araligi: 1.5 });
});

test("BEP belgesi eklenir, indirilir, onayla silinir; içeriği okunmaz", async () => {
  const k = userEvent.setup({ applyAccept: false });
  render(<OgrenciDetayi ogrenciId="ogr-b" />);
  const sec = await screen.findByLabelText("Belge ekle");
  await k.upload(sec, new File(["x"], "bep.txt"));
  expect(await uyari()).toContain("yalnızca PDF veya Word");
  const belge = new File(["gizli içerik"], "bep.pdf", { type: "application/pdf" });
  const okuma = [vi.spyOn(belge, "text"), vi.spyOn(belge, "arrayBuffer")];
  await k.upload(sec, belge);
  await screen.findByText("bep.pdf");
  for (const o of okuma) expect(o).not.toHaveBeenCalled();
  await k.click(screen.getByRole("button", { name: "İndir" }));
  await waitFor(() => expect(dosyaIndir).toHaveBeenCalledWith(expect.any(Blob), "bep.pdf"));
  // Dar ekranda (telefon) PDF yeni sekmede açılır; sekme, açan sayfaya erişemez.
  vi.stubGlobal("matchMedia", (q: string) => ({ matches: false, media: q, addEventListener: () => undefined, removeEventListener: () => undefined }));
  const sekme = { opener: window as Window | null, location: { href: "" }, close: vi.fn() };
  const ac = vi.spyOn(window, "open").mockReturnValue(sekme as unknown as Window);
  await k.click(screen.getByRole("button", { name: "Görüntüle" }));
  expect(ac).toHaveBeenCalledWith("", "_blank");
  await waitFor(() => expect(pdfGoster).toHaveBeenCalledWith(sekme, expect.any(Blob)));
  expect(sekme.opener).toBeNull();
  // Sekme açılamazsa hata gösterilir.
  ac.mockReturnValue(null);
  await k.click(screen.getByRole("button", { name: "Görüntüle" }));
  expect(await uyari()).toContain("Yeni sekme açılamadı");
  ac.mockRestore();
  // Dar ekranda Word belgesi yalnızca indirilir.
  await k.upload(screen.getByLabelText("Belgeyi değiştir"), new File(["x"], "bep.docx"));
  await screen.findByText("bep.docx");
  expect(screen.queryByRole("button", { name: "Görüntüle" })).toBeNull();
  expect(screen.getByRole("button", { name: "İndir" })).toBeTruthy();
  await k.upload(screen.getByLabelText("Belgeyi değiştir"), belge);
  await screen.findByText("bep.pdf");
  // Kısa basış silmez; 1,5 sn basılı tutmak siler.
  await k.click(screen.getByRole("button", { name: /Belgeyi sil/ }));
  expect(screen.getByText("bep.pdf")).toBeTruthy();
  expect((await sahteApi.ogrenci("ogr-b")).bep).not.toBeNull();
  await basiliTut(k, screen.getByRole("button", { name: /Belgeyi sil/ }), () => expect(screen.queryByText("bep.pdf")).toBeNull());
  expect((await sahteApi.ogrenci("ogr-b")).bep).toBeNull();
});

test("geniş ekranda BEP belgesi örnek kâğıdın yerinde açılır, kapanınca kâğıt geri gelir", async () => {
  const k = userEvent.setup();
  vi.stubGlobal("matchMedia", (q: string) => ({ matches: q.includes("min-width"), addEventListener: () => undefined, removeEventListener: () => undefined }));
  const olustur = vi.fn<(b: Blob) => string>(() => "blob:belge");
  const birak = vi.fn();
  URL.createObjectURL = olustur;
  URL.revokeObjectURL = birak;
  const ac = vi.spyOn(window, "open");
  render(<OgrenciDetayi ogrenciId="ogr-b" />);
  await k.upload(await screen.findByLabelText("Belge ekle"), new File(["x"], "bep.pdf", { type: "application/pdf" }));
  await k.click(await screen.findByRole("button", { name: "Görüntüle" }));
  expect((await screen.findByTitle("BEP belgesi: bep.pdf")).getAttribute("src")).toBe("blob:belge");
  expect(olustur.mock.calls.at(-1)![0].type).toBe("application/pdf");
  expect(screen.queryByText("Örnek kâğıt")).toBeNull();
  expect(ac).not.toHaveBeenCalled();
  await k.click(screen.getByRole("button", { name: "Örnek kâğıda dön" }));
  expect(screen.getByText("Örnek kâğıt")).toBeTruthy();
  expect(screen.queryByTitle("BEP belgesi: bep.pdf")).toBeNull();
  expect(birak).toHaveBeenCalledWith("blob:belge");
});

test("geniş ekranda Word BEP belgesi yanda, betik çalışmayan çerçevede açılır", async () => {
  const k = userEvent.setup();
  vi.stubGlobal("matchMedia", (q: string) => ({ matches: q.includes("min-width"), addEventListener: () => undefined, removeEventListener: () => undefined }));
  const ac = vi.spyOn(window, "open");
  render(<OgrenciDetayi ogrenciId="ogr-b" />);
  await k.upload(await screen.findByLabelText("Belge ekle"), new File(["x"], "bep.docx"));
  await k.click(await screen.findByRole("button", { name: "Görüntüle" }));
  const cerceve = await screen.findByTitle("BEP belgesi: bep.docx");
  expect(cerceve.getAttribute("sandbox")).toBe("allow-same-origin");
  expect(cerceve.getAttribute("srcdoc")).toContain("default-src 'none'");
  fireEvent.load(cerceve); // jsdom srcdoc yüklemez
  await waitFor(() => expect(renderAsync).toHaveBeenCalledWith(expect.any(Blob), expect.anything(), expect.anything(), expect.objectContaining({ renderAltChunks: false })));
  expect(screen.queryByText("Örnek kâğıt")).toBeNull();
  expect(ac).not.toHaveBeenCalled();
  await k.click(screen.getByRole("button", { name: "Belgeyi kapat" }));
  expect(screen.getByText("Örnek kâğıt")).toBeTruthy();
});

test("görüntülenen belge her zaman PDF türüyle açılır", async () => {
  const { pdfGoster: asil } = await vi.importActual<typeof import("../src/arayuz/dosyaIndir")>("../src/arayuz/dosyaIndir");
  const olustur = vi.fn<(b: Blob) => string>(() => "blob:deneme");
  URL.createObjectURL = olustur;
  const sekme = { location: { href: "" } };
  asil(sekme as unknown as Window, new Blob(["<script></script>"], { type: "text/html" }));
  expect(olustur.mock.calls[0]![0].type).toBe("application/pdf");
  expect(sekme.location.href).toBe("blob:deneme");
});

test("ön ayar yalnızca alanları doldurur; düzey kaydedilmez, tanı yazmaz", async () => {
  const k = userEvent.setup();
  const kaydet = vi.spyOn(sahteApi, "ayarKaydet");
  render(<OgrenciDetayi ogrenciId="ogr-a" />);
  await k.click(await screen.findByRole("button", { name: "Çok destek" }));
  expect(screen.getByRole("button", { name: /Çok destek/ }).getAttribute("aria-pressed")).toBe("true");
  expect(document.body.textContent).not.toMatch(/disleksi/i);
  await k.click(screen.getByRole("button", { name: "Kaydet" }));
  await screen.findByText("Ayarlar kaydedildi.");
  expect(kaydet.mock.calls[0]![1]).toEqual({ max_kelime: 6, yazi_tipi: "arial", punto: 18, satir_araligi: 2, renkli_hece: false, opendyslexic: false, harf_araligi: true, kalin_sayilar: false, cumle_boslugu: true });
  kaydet.mockRestore();
});

test("öğrenci ancak basılı tutulunca silinir, kâğıtları da gider", async () => {
  const k = userEvent.setup();
  render(<OgrenciDetayi ogrenciId="ogr-a" />);
  const dugme = await screen.findByRole("button", { name: /Öğrenciyi sil/ });
  expect(screen.getByText(/BEP belgesi ve uyarlanmış kâğıtları da silinir/)).toBeTruthy();
  // Erken bırakmak vazgeçmektir.
  dugme.focus();
  await k.keyboard("{Enter>}");
  await new Promise((r) => setTimeout(r, 400));
  await k.keyboard("{/Enter}");
  await new Promise((r) => setTimeout(r, 1500));
  expect((await sahteApi.ogrenciler()).ogrenciler).toHaveLength(2);
  // Ekran okuyucunun "click"i silmez, onay sorar.
  const sor = vi.spyOn(window, "confirm").mockReturnValue(false);
  fireEvent.click(dugme);
  expect(sor).toHaveBeenCalledOnce();
  expect((await sahteApi.ogrenciler()).ogrenciler).toHaveLength(2);
  await k.keyboard("[Space>]");
  await waitFor(() => expect(git.replace).toHaveBeenLastCalledWith("/ogrenciler"), { timeout: 3000 });
  expect((await sahteApi.kagit("kagit-001")).uyarlanmis_kagitlar.map((u) => u.ogrenci_id)).toEqual(["ogr-b"]);
});

test("yazdır: numaranın sahibi ekranda yazar, yalnızca seçilenler tek PDF'e girer, silinme zamanı görünür", async () => {
  const k = userEvent.setup();
  render(<Yazdir kagitId="kagit-001" />);
  await k.click(await screen.findByRole("button", { name: "2 kâğıdı tek PDF olarak indir" }));
  await waitFor(() => expect(dosyaIndir).toHaveBeenLastCalledWith(expect.any(Blob), "kagit-1-2.pdf"));
  expect(screen.getByText(/Özgün dosya sunucudan silinecek/).textContent).toContain("20 Aralık");
  expect(await screen.findAllByRole("img", { name: "Özgün kâğıdın 1. sayfası" })).toHaveLength(2);
  expect(screen.getAllByRole("img", { name: "Uyarlanmış kâğıdın 1. sayfası" })).toHaveLength(2);
  await k.click(screen.getByRole("checkbox", { name: "□ 1: Öğrenci A" }));
  expect(screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent)).toEqual(["□ 2: Öğrenci B"]);
  // Öğrenci B'nin ayarı 16 punto.
  expect(screen.getByText(/Bu kâğıt sınıfınkinden farklı görünecek/)).toBeTruthy();
  // Önceki indirme düğmede 2 sn "Tamam" yazar.
  await k.click(await screen.findByRole("button", { name: "PDF indir" }, { timeout: 3000 }));
  await waitFor(() => expect(dosyaIndir).toHaveBeenLastCalledWith(expect.any(Blob), "kagit-2.pdf"));
  expect(vi.mocked(pdfYap)).toHaveBeenCalledTimes(2);
  expect(vi.mocked(kagitlariHazirla)).toHaveBeenCalledOnce();
});

test("yazdır: onaysız kâğıt seçilemez", async () => {
  const b = (await sahteApi.kagit("kagit-001")).uyarlanmis_kagitlar[1]!;
  await sahteApi.soruYenidenUret(b.sorular[0]!.id);
  render(<Yazdir kagitId="kagit-001" />);
  expect((await screen.findByRole<HTMLInputElement>("checkbox", { name: /Öğrenci B/ })).disabled).toBe(true);
  await screen.findByRole("button", { name: "PDF indir" });
  expect(vi.mocked(kagitlariHazirla).mock.calls[0]![1].idler).toEqual(["uk-kagit-001-1"]);
});

test("yazdır: Word kâğıdında .docx iner, özgünü silindiyse yeniden yükleme istenir", async () => {
  const k = userEvent.setup();
  render(<Yazdir kagitId="kagit-003" />);
  const dugme = await screen.findByRole("button", { name: "□ 1 için .docx indir" });
  expect(screen.queryByRole("button", { name: /PDF/ })).toBeNull();
  await k.click(dugme);
  await waitFor(() => expect(dosyaIndir).toHaveBeenLastCalledWith(expect.any(Blob), "kagit-1.docx"));
  vi.spyOn(sahteApi, "word").mockRejectedValueOnce(new ApiHatasi(410, "OZGUN_SILINDI", "Özgün dosya silindi."));
  await k.click(dugme);
  expect(await uyari()).toContain("Kâğıdı yeniden yükleyin");
});

test("yazdır: özgün dosyası silinmiş kâğıtta ve sayfa 410 dönünce yeniden yükleme istenir", async () => {
  render(<Yazdir kagitId="kagit-000" />);
  expect(await uyari()).toContain("Kâğıdı yeniden yükleyin");
  expect(screen.queryByRole("button", { name: /indir/ })).toBeNull();
  cleanup();
  vi.mocked(kagitlariHazirla).mockRejectedValueOnce(new ApiHatasi(410, "OZGUN_SILINDI", "Özgün dosya silindi."));
  render(<Yazdir kagitId="kagit-001" />);
  expect(await uyari()).toContain("Kâğıdı yeniden yükleyin");
});

test.each([
  ["kâğıtlar", <AnaSayfa key="a" />, "kagitlar", { kagitlar: [] }, "Henüz kâğıt yok."],
  ["öğrenciler", <Ogrenciler key="b" />, "ogrenciler", { ogrenciler: [] }, "Henüz öğrenci yok."],
] as const)("%s listesinde yükleniyor, hata ve boş durumu var", async (_, ekran, uc, bos, yazi) => {
  const k = userEvent.setup();
  vi.spyOn(sahteApi, uc).mockRejectedValueOnce(new Error("Sunucuya ulaşılamadı.")).mockResolvedValueOnce(bos as never);
  render(ekran);
  expect(screen.getByRole("status").textContent).toContain("yükleniyor");
  expect(await uyari()).toContain("Sunucuya ulaşılamadı.");
  await k.click(screen.getByRole("button", { name: "Yeniden dene" }));
  expect(await screen.findByText(new RegExp(yazi))).toBeTruthy();
});

test("ana sayfada son kâğıtlar ve yeni kâğıt bağlantısı var", async () => {
  render(<AnaSayfa />);
  expect(screen.getByRole("link", { name: "Yeni kâğıt" }).getAttribute("href")).toBe("/yeni");
  const liste = within(await screen.findByRole("list"));
  expect(liste.getAllByRole("link")[0]!.textContent).toContain("Word'den Gelen Kâğıt");
});
