import { Document, Font, Image, Page, Text, View } from "@react-pdf/renderer";
import type { HazirKagit } from "./hazirla";
import { cizimParcalari } from "./hece";
import { HARF_EM, KELIME_EM, PUNTO_MM } from "./olcum";
import { YAZI_TIPLERI } from "./yaziTipi";
import { ISARET } from "./yerlesim";

const pt = (mm: number) => mm / PUNTO_MM;
const DIP_PAYI_PT = 0.5;

/** Yazı tipi dosyası ancak kullanılınca okunur. `kok`: `public/` klasörünün adresi veya yolu. */
export function yaziTipleriniKaydet(kok = "") {
  for (const { aile, yol, kalin } of Object.values(YAZI_TIPLERI)) Font.register({ family: aile, fonts: [{ src: kok + yol }, { src: kok + kalin, fontWeight: 700 }] });
  Font.registerHyphenationCallback((kelime) => [kelime]);
}

/** Kâğıtta öğrenci adı bulunmaz; kime ait olduğu yalnızca □ yanındaki numaradan bilinir. */
export function KagitPdf({ kagitlar }: { kagitlar: HazirKagit[] }) {
  return (
    <Document title={`Kâğıt ${kagitlar.map((k) => k.isaret_no).join(", ")}`} language="tr">
      {kagitlar.flatMap((kagit) => kagit.sayfalar.map((sayfa, i) => (
        <Page key={`${kagit.isaret_no}-${i}`} size={[pt(sayfa.genislik_mm), pt(sayfa.yukseklik_mm)]} style={{ fontFamily: YAZI_TIPLERI[kagit.yazi_tipi].aile }}>
          {sayfa.ogeler.map((oge, j) => {
            const kutu = {
              position: "absolute" as const,
              left: pt(oge.x_mm),
              top: pt(oge.y_mm),
              width: pt(oge.genislik_mm),
              // Sayfa kenarında biten parçayı (çerçeve çizgisi) react-pdf kayan nokta payıyla taşma
              // sayıp sayfa bölmeye girer ve dönmez; kutu dibin hemen üstünde kesilir.
              height: Math.min(pt(oge.yukseklik_mm), pt(sayfa.yukseklik_mm - oge.y_mm) - DIP_PAYI_PT),
            };
            if (oge.tur === "goruntu") return <Image key={j} src={oge.src} style={kutu} />;
            const { metin } = oge;
            const satir = (x_mm: number, y_mm: number) => ({
              ...(kagit.harf_araligi ? { letterSpacing: metin.punto * HARF_EM, wordSpacing: metin.punto * KELIME_EM } : {}),
              position: "absolute" as const,
              left: pt(x_mm),
              top: pt(y_mm),
              // Satırlar ölçülürken bölündü; pay, react-pdf'in yeniden bölmesini önler.
              width: pt(oge.genislik_mm - x_mm) + metin.punto,
              fontSize: metin.punto,
              // Ölçülen satır boyuyla çizilen aynı olsun.
              lineHeight: metin.satir_boyu_mm / (metin.punto * PUNTO_MM),
            });
            return (
              <View key={j} style={kutu}>
                {metin.etiket ? <Text style={satir(0, 0)}>{metin.etiket}</Text> : null}
                {metin.satirlar.map((s, no) => (
                  <Text key={no} style={satir(s.x_mm, s.y_mm)}>
                    {kagit.renkli_hece || kagit.kalin_sayilar
                      ? cizimParcalari(s.metin, kagit).map((p, n) => <Text key={n} style={{ ...(p.renk ? { color: p.renk } : {}), ...(p.kalin ? { fontWeight: 700 } : {}) }}>{p.metin}</Text>)
                      : s.metin}
                  </Text>
                ))}
              </View>
            );
          })}
          <View
            style={{
              position: "absolute",
              left: pt(sayfa.isaret.x_mm),
              top: pt(sayfa.isaret.y_mm),
              width: pt(ISARET.genislik_mm),
              height: pt(ISARET.yukseklik_mm),
              flexDirection: "row",
              alignItems: "center",
              justifyContent: "flex-end",
            }}
          >
            <View style={{ width: 8, height: 8, border: "1pt solid #111", marginRight: 3 }} />
            {/* Uzun satırlı yazı tipi bu kutuya sığmaz ve react-pdf numarayı basmaz; numara hep aynı yazı tipiyledir. */}
            <Text style={{ fontSize: 9, fontFamily: YAZI_TIPLERI.arial.aile }}>{kagit.isaret_no}</Text>
          </View>
        </Page>
      )))}
    </Document>
  );
}
