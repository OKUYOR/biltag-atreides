// @vitest-environment jsdom
// B7: tema, yüksek kontrast, hareket ve okuma ayarları yalnızca cihazda durur.
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import Ayarlar from "../src/app/ayarlar/page";
import { GORUNUM_ANAHTARI, ILK_GORUNUM } from "../src/arayuz/ilkGorunum";

const kok = () => document.documentElement.dataset;
const ilkAcilis = () => new Function(ILK_GORUNUM)();
const sistem = (...tercihler: string[]) =>
  vi.stubGlobal("matchMedia", (s: string) => ({ matches: tercihler.some((t) => s.includes(t)) }));

beforeEach(() => {
  localStorage.clear();
  for (const ad of Object.keys(kok())) delete kok()[ad];
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("ilk açılış sistem tercihini alır", () => {
  sistem("color-scheme: dark", "contrast: more", "reduced-motion");
  ilkAcilis();
  expect({ ...kok() }).toEqual({ tema: "koyu", kontrast: "yuksek", hareket: "az" });
});

test("kayıtlı seçim sistem tercihinden üstündür", () => {
  sistem("color-scheme: dark", "contrast: more");
  localStorage.setItem(GORUNUM_ANAHTARI, JSON.stringify({ tema: "acik", kontrast: false, yazi: true }));
  ilkAcilis();
  expect({ ...kok() }).toEqual({ tema: "acik", yazi: "destek" });
});

test("Ayarlar ekranındaki seçimler uygulanır ve yalnızca seçilen saklanır", async () => {
  sistem();
  ilkAcilis();
  const k = userEvent.setup();
  render(<Ayarlar />);
  await k.click(screen.getByRole("radio", { name: "Koyu" }));
  await k.click(screen.getByRole("switch", { name: "Yüksek kontrast" }));
  await k.click(screen.getByRole("radio", { name: "OpenDyslexic" }));
  await k.click(screen.getByRole("switch", { name: "Geniş harf ve satır aralığı" }));
  expect({ ...kok() }).toEqual({ tema: "koyu", kontrast: "yuksek", yazi: "destek", aralik: "genis" });
  expect(JSON.parse(localStorage.getItem(GORUNUM_ANAHTARI)!)).toEqual({ tema: "koyu", kontrast: true, yazi: true, aralik: true });
  await k.click(screen.getByRole("switch", { name: "Yüksek kontrast" }));
  expect(kok().kontrast).toBeUndefined();
  expect(screen.getByRole("switch", { name: "Yüksek kontrast" }).getAttribute("aria-checked")).toBe("false");
  expect(document.body.textContent).not.toMatch(/disleksi/i);
});
