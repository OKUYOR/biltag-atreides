/** Görünüm seçimi yalnızca bu cihazda durur; sunucuya gitmez. */
export const GORUNUM_ANAHTARI = "bep-gorunum";

/**
 * <head> içinde, sayfa çizilmeden çalışır: kayıtlı seçimi, yoksa sistem tercihini <html>'e yazar.
 * Düz yazı olarak gömülür; dışarıdaki hiçbir şeye başvuramaz.
 */
export const ILK_GORUNUM = `(() => {
  var s = {};
  try { s = JSON.parse(localStorage.getItem("${GORUNUM_ANAHTARI}")) || {}; } catch (e) {}
  var d = document.documentElement.dataset;
  var sistem = function (q) { return !!window.matchMedia && matchMedia(q).matches; };
  d.tema = s.tema || (sistem("(prefers-color-scheme: dark)") ? "koyu" : "acik");
  if (s.kontrast === undefined ? sistem("(prefers-contrast: more)") : s.kontrast) d.kontrast = "yuksek";
  if (s.hareket === undefined ? sistem("(prefers-reduced-motion: reduce)") : s.hareket) d.hareket = "az";
  if (s.yazi) d.yazi = "destek";
  if (s.aralik) d.aralik = "genis";
})()`;
