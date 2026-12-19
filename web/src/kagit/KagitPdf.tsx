import { Document, Font, Image, Page, Text, View } from "@react-pdf/renderer";
import type { HazirKagit } from "./hazirla";
import { PUNTO_MM, SATIR_ARALIGI } from "./olcum";
import { ISARET } from "./yerlesim";

const AILE = "Liberation Sans";
const pt = (mm: number) => mm / PUNTO_MM;

/** `src`: yazı tipi dosyasının adresi veya veri adresi. */
export function yaziTipiniKaydet(src: string) {
  Font.register({ family: AILE, src });
  Font.registerHyphenationCallback((kelime) => [kelime]);
}

/** Kâğıtta öğrenci adı bulunmaz; kime ait olduğu yalnızca □ yanındaki numaradan bilinir. */
export function KagitPdf({ kagit }: { kagit: HazirKagit }) {
  return (
    <Document title={`Kâğıt ${kagit.isaret_no}`} language="tr">
      {kagit.sayfalar.map((sayfa, i) => (
        <Page key={i} size={[pt(sayfa.genislik_mm), pt(sayfa.yukseklik_mm)]} style={{ fontFamily: AILE }}>
          {sayfa.ogeler.map((oge, j) => {
            const kutu = {
              position: "absolute" as const,
              left: pt(oge.x_mm),
              top: pt(oge.y_mm),
              width: pt(oge.genislik_mm),
              height: pt(oge.yukseklik_mm),
            };
            if (oge.tur === "goruntu") return <Image key={j} src={oge.src} style={kutu} />;
            const { metin } = oge;
            const satir = (x_mm: number, no: number) => ({
              position: "absolute" as const,
              left: pt(x_mm),
              top: pt(no * metin.satir_boyu_mm),
              // Satırlar ölçülürken bölündü; pay, react-pdf'in yeniden bölmesini önler.
              width: pt(oge.genislik_mm - x_mm) + metin.punto,
              fontSize: metin.punto,
              lineHeight: SATIR_ARALIGI,
            });
            return (
              <View key={j} style={kutu}>
                {metin.etiket ? <Text style={satir(0, 0)}>{metin.etiket}</Text> : null}
                {metin.satirlar.map((s, no) => (
                  <Text key={no} style={satir(s.x_mm, no)}>{s.metin}</Text>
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
            <Text style={{ fontSize: 9 }}>{kagit.isaret_no}</Text>
          </View>
        </Page>
      ))}
    </Document>
  );
}
