// QR code for the Phone Veil pair link, drawn with the vendored qrcode-generator 2.0.4
// (Kazuhiko Arase, MIT; see ../../../vendor/README.md). Output is one SVG <path>: no text, so the
// link (and its one-time pair code) never appears as words in the page.
import qrcode from "../../../vendor/qrcode.js";

export function qrSvg(text) {
  const q = qrcode(0, "M");
  q.addData(String(text), "Byte");
  q.make();
  const n = q.getModuleCount(), quiet = 4, size = n + quiet * 2;
  let d = "";
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) d += "M" + (c + quiet) + " " + (r + quiet) + "h1v1h-1z";
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 " + size + " " + size);
  svg.setAttribute("shape-rendering", "crispEdges");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const bg = document.createElementNS(ns, "rect");
  bg.setAttribute("width", "100%"); bg.setAttribute("height", "100%"); bg.setAttribute("fill", "#FFFFFF");
  const p = document.createElementNS(ns, "path");
  p.setAttribute("fill", "#111111"); p.setAttribute("d", d);
  svg.append(bg, p);
  return { svg, modules: n };
}
