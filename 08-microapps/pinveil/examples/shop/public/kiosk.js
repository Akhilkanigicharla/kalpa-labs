// The kiosk page: ask who it is, open the PinVeil pad, then ask OUR server whether to approve.
// The page never learns the PIN or the result from PinVeil; only our server's answer counts.
const $ = (id) => document.getElementById(id);
const post = (path, body) => fetch(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) })
  .then((r) => r.json()).catch(() => ({ error: "Can't reach the shop's server. Please ask staff." }));
const show = (text, kind) => { $("status").textContent = text; $("status").className = kind || ""; };
let pad = null;

async function begin(mode) {
  const customer = $("customer").value.trim();
  if (!customer) return show("Type your customer number first.", "bad");
  if (pad) pad.destroy();
  show("");
  const s = await post("/start", { customer, mode });
  if (s.error) return show(s.error, "bad");
  pad = PinVeil.mount("#pad", { session: s.session, token: s.token, pairUrl: s.pairUrl, apiBase: s.apiBase,
    onError: (e) => show(e.message, "bad"),
    onDone: async ({ session }) => {
      const r = await post("/finish", { session });
      pad.destroy(); pad = null;
      if (r.error) show(r.error, "bad");
      else if (r.approved) show("Approved. Your store credit is ready.", "ok");
      else show(r.wait_s ? `Too many wrong tries. Please wait ${r.wait_s} seconds, then try again.` : "That PIN didn't match. Please try again.", "bad");
    } });
}
document.querySelectorAll("[data-mode]").forEach((b) => b.addEventListener("click", () => begin(b.dataset.mode)));
$("who").addEventListener("submit", (e) => { e.preventDefault(); begin("shuffle"); });
