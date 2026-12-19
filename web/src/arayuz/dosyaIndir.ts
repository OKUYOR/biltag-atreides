/** Açılmış sekmede PDF gösterir. Tür sabitlenir: dosyanın içi başka olsa da sayfa olarak çalışmaz. */
export function pdfGoster(sekme: Window, blob: Blob) {
  const adres = URL.createObjectURL(new Blob([blob], { type: "application/pdf" }));
  sekme.location.href = adres;
  setTimeout(() => URL.revokeObjectURL(adres), 60_000);
}

export function dosyaIndir(blob: Blob, ad: string) {
  const adres = URL.createObjectURL(blob);
  const bag = document.createElement("a");
  bag.href = adres;
  bag.download = ad;
  bag.click();
  setTimeout(() => URL.revokeObjectURL(adres), 60_000);
}
