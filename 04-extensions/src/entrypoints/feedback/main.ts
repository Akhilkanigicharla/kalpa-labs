import "../popup/style.css";
import "../options/options.css";
import "./feedback.css";
import { STORE_REVIEW_URL } from "../../lib/feedback";
import { FEEDBACK_MAX } from "../../lib/telemetry";
import { askConsent } from "../../lib/consent";
import { startI18n } from "../../lib/i18n-dom";
void startI18n();   // v0.6: Romanian (and later more) without touching the English text below

// v0.5 feedback page. Sends only when the person presses Send; the draft is kept in this tab if sending fails
// (UX pattern: never lose what someone typed). The background checks everything again (lib/telemetry.ts).
const send = <T = Record<string, unknown>>(msg: object) =>
  (browser.runtime.sendMessage(msg) as Promise<T & { ok: boolean; error?: string }>).catch(() => ({ ok: false, error: "Tab Lifeboat is busy. Try again." }) as T & { ok: boolean; error?: string });
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const DRAFT = "tl-feedback-draft";

const params = new URLSearchParams(location.search);
const topic = params.get("topic"); if (topic) { const r = document.querySelector<HTMLInputElement>(`input[name=topic][value="${CSS.escape(topic)}"]`); if (r) r.checked = true; }
const where = params.get("from") ?? "popup";
void send({ type: "track", name: "feedback_opened", text: JSON.stringify({ where: ["popup", "options", "toast"].includes(where) ? where : "popup" }) });

const text = $<HTMLTextAreaElement>("text"), email = $<HTMLInputElement>("email");
try { const d = sessionStorage.getItem(DRAFT); if (d) text.value = d; } catch { /* storage may be off */ }
const left = () => { $("left").textContent = (FEEDBACK_MAX - text.value.length).toLocaleString("en-US"); try { sessionStorage.setItem(DRAFT, text.value); } catch { /* ignore */ } };
text.addEventListener("input", left); left();
email.addEventListener("blur", () => { email.toggleAttribute("aria-invalid", !!email.value.trim() && !email.checkValidity()); });

$<HTMLFormElement>("form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = $("msg"); msg.classList.remove("warn");
  if (text.value.trim().length < 3) { msg.textContent = "Please write a few words first."; msg.classList.add("warn"); text.focus(); return; }
  if (email.value.trim() && !email.checkValidity()) { msg.textContent = "That email address doesn't look right. Leave it empty if you don't want a reply."; msg.classList.add("warn"); email.focus(); return; }
  if (!(await askConsent(email.value.trim() ? "feedbackEmail" : "feedback"))) { msg.textContent = "Firefox asked, and the answer was no, so nothing was sent. Your message is still here."; msg.classList.add("warn"); return; }
  const rating = Number(document.querySelector<HTMLInputElement>("input[name=rating]:checked")?.value) || undefined;
  const b = $<HTMLButtonElement>("send"); b.disabled = true; b.textContent = "Sending…";
  const r = await send({ type: "feedback-send", text: JSON.stringify({ rating, topic: document.querySelector<HTMLInputElement>("input[name=topic]:checked")?.value, text: text.value, email: email.value, tech: $<HTMLInputElement>("tech").checked }) });
  b.disabled = false; b.textContent = "Send feedback";
  if (!r.ok) { msg.textContent = r.error || "Couldn't send. Your message is still here; try again."; msg.classList.add("warn"); return; }
  try { sessionStorage.removeItem(DRAFT); } catch { /* ignore */ }
  $("form").hidden = true; $("done").hidden = false;
  // Store link for every rating (no review gating); the thank-you line only fits happy ratings.
  $("store-ask").hidden = (rating ?? 0) < 4; $("rate").hidden = false;
  $("done").querySelector("h2")?.focus();
});
$("rate").addEventListener("click", () => void browser.tabs.create({ url: STORE_REVIEW_URL }));
$("another").addEventListener("click", () => { $<HTMLFormElement>("form").reset(); left(); $("msg").textContent = ""; $("done").hidden = true; $("form").hidden = false; text.focus(); });
$("close").addEventListener("click", () => window.close());
