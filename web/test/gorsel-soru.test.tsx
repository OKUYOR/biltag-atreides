// @vitest-environment jsdom
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { soruyuUyarla } from "../src/api/sahte/veri";
import type { Soru, UyarlanmisSoru } from "../src/api/tipler";
import { SoruKarsilastirma } from "../src/app/kagit/[id]/karsilastir/SoruKarsilastirma";

afterEach(cleanup);

const asil: Soru = {
  id: "soru-gorsel", sira: 1, etiket: "1.", siklar: null, atla: false, asil_islem: null, asil_cevap: null,
  asil_metin: "Aşağıdaki grafiğe göre en çok ve en az satış arasındaki fark kaçtır?",
};
const temel = soruyuUyarla("a", asil, 10, ["Aşağıdaki grafiğe bak.", "Fark kaçtır?"]);
const hesaplanmayan = { gecti: true, asil: null, yeni: null, hesaplanmadi: true };

function ciz(gecti: boolean) {
  const yeni: UyarlanmisSoru = {
    ...temel,
    durum: gecti ? "gecti" : "durduruldu",
    gerekce: gecti ? "Cevap görsele bağlı, hesaplanmadı; metin denetlendi." : "Asıl metinde 'grafik' geçiyor, yenisinde yok.",
    denetim: {
      ...temel.denetim, islem: hesaplanmayan, cevap: hesaplanmayan,
      gonderme: { gecti, eksik: gecti ? [] : ["grafik"], asil_oncul: [], yeni_oncul: [] },
    },
  };
  render(<SoruKarsilastirma asil={asil} yeni={yeni} mesgul={false} yap={async () => true} vazgec={() => {}} degisti={() => {}} />);
  return within(screen.getByRole("list", { name: "Denetim" })).getAllByRole("listitem").map((l) => l.textContent);
}

test("görsele bağlı soruda cevap için Eşleşiyor yazmaz", () => {
  const kutular = ciz(true);
  expect(kutular).toEqual(expect.arrayContaining(["İşlem·Hesaplanmadı", "Cevap·Hesaplanmadı", "Görsel ve öncüller·Korundu"]));
  expect(screen.getByText("Cevap görsele bağlı, hesaplanmadı; metin denetlendi.")).toBeTruthy();
});

test("görsele gönderme silinince durdurma nedeni yazar", () => {
  expect(ciz(false)).toContain("Görsel ve öncüller·Değişti");
  const durdurma = screen.getByRole("group", { name: "Durdurma gerekçesi" });
  expect(durdurma.textContent).toContain("Durduruldu: görsele gönderme veya öncül değişti");
  expect(durdurma.textContent).toContain("Asıl metinde 'grafik' geçiyor");
});
