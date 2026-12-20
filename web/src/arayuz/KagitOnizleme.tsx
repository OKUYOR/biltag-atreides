import type { HazirKagit } from "@/kagit/hazirla";
import { cizimParcalari } from "@/kagit/hece";
import { HARF_EM, KELIME_EM, PUNTO_MM } from "@/kagit/olcum";
import { YAZI_TIPLERI } from "@/kagit/yaziTipi";
import { ISARET } from "@/kagit/yerlesim";

/** PDF'e basılacak sayfaların ekrandaki karşılığı; birimi milimetredir. */
export function KagitOnizleme({ kagit, yalniz }: { kagit: HazirKagit; /** Yalnızca bu sıradaki sayfa. */ yalniz?: number }) {
  return kagit.sayfalar.map((sayfa, i) => yalniz !== undefined && yalniz !== i ? null : (
    <svg
      key={i}
      role="img"
      aria-label={`Uyarlanmış kâğıdın ${i + 1}. sayfası`}
      viewBox={`0 0 ${sayfa.genislik_mm} ${sayfa.yukseklik_mm}`}
      className="kagit block w-full border border-cizgi bg-white"
      fontFamily={`"${YAZI_TIPLERI[kagit.yazi_tipi].aile}"`}
      fill="#000"
    >
      {sayfa.ogeler.map((oge, j) => {
        if (oge.tur === "goruntu")
          return <image key={j} href={oge.src} x={oge.x_mm} y={oge.y_mm} width={oge.genislik_mm} height={oge.yukseklik_mm} preserveAspectRatio="none" />;
        const { metin } = oge;
        const taban = (y_mm: number) => oge.y_mm + y_mm + metin.taban_mm;
        const em = metin.punto * PUNTO_MM;
        return (
          <g key={j} fontSize={em} letterSpacing={kagit.harf_araligi ? em * HARF_EM : undefined} wordSpacing={kagit.harf_araligi ? em * KELIME_EM : undefined}>
            {metin.etiket && <text x={oge.x_mm} y={taban(0)}>{metin.etiket}</text>}
            {metin.satirlar.map((s, no) => (
              <text key={no} x={oge.x_mm + s.x_mm} y={taban(s.y_mm)}>
                {kagit.renkli_hece || kagit.kalin_sayilar
                  ? cizimParcalari(s.metin, kagit).map((p, n) => <tspan key={n} fill={p.renk} fontWeight={p.kalin ? 700 : undefined}>{p.metin}</tspan>)
                  : s.metin}
              </text>
            ))}
          </g>
        );
      })}
      <text x={sayfa.isaret.x_mm + ISARET.genislik_mm} y={sayfa.isaret.y_mm + ISARET.yukseklik_mm - 1.4} fontSize={9 * PUNTO_MM} fontFamily={`"${YAZI_TIPLERI.arial.aile}"`} textAnchor="end">
        □ {kagit.isaret_no}
      </text>
    </svg>
  ));
}
