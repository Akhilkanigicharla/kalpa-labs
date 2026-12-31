// The QR drawing for the pay sheet's "another device" code (site: /pay/qr.min.js). qrcode-generator 2.0.4 by Kazuhiko Arase, MIT,
// the same vendored copy Kalpa QR uses. Gives one SVG with no words in it, so the private link never shows as text.
import qrcode from "../../../qr/vendor/qrcode.js";

const NS = "http://www.w3.org/2000/svg";
function shape(name, attrs) {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  return e;
}
window.kalpaQr = (text) => {
  const q = qrcode(0, "M");
  q.addData(String(text), "Byte");
  q.make();
  const n = q.getModuleCount(), size = n + 8;
  let d = "";
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) d += `M${c + 4} ${r + 4}h1v1h-1z`;
  const svg = shape("svg", { viewBox: `0 0 ${size} ${size}`, role: "img", "shape-rendering": "crispEdges" });
  svg.append(shape("rect", { width: size, height: size, fill: "#fff" }), shape("path", { d, fill: "#111" }));
  return svg;
};
