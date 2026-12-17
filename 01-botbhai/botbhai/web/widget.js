/* BotBhai website widget (Kalpavruksha: hero canopy green #1D3A25 + fruit-gold ring #C38E12): <script src="https://SITE/widget.js" data-client="CLIENT-UUID" data-niche="clinic" data-privacy="https://your-site/privacy" defer></script>
   Audit 17 Dec 2026: the chat page loads only on the first tap (it used to download on every page view of the client's
   site); the launcher tells screen readers whether the chat is open, moves focus into the chat and back, closes on
   Escape (also from inside the chat, which posts "close" to this page), and gives press feedback. All styling is set
   through the style property, so a strict CSP on the client's site still works. */
(function () {
  var s = document.currentScript, client = s.getAttribute("data-client"), niche = s.getAttribute("data-niche") || "";
  var privacy = s.getAttribute("data-privacy") || ""; // the client's own privacy notice (https only; page.js checks it again)
  var base = s.src.replace(/widget\.js.*$/, ""), origin = new URL(base).origin;
  var CHAT = '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round" aria-hidden="true"><path d="M4 5.5h16v10H9l-5 4z"/></svg>';
  var CLOSE = '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';
  var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var RING = "0 0 0 3px #C38E12,0 6px 20px rgba(29,58,37,.35)";
  var btn = document.createElement("button");
  btn.type = "button"; btn.setAttribute("aria-label", "Chat with us"); btn.setAttribute("aria-expanded", "false");
  btn.setAttribute("aria-controls", "botbhai-chat"); btn.innerHTML = CHAT;
  btn.style.cssText = "position:fixed;right:18px;bottom:18px;width:60px;height:60px;border-radius:50%;border:0;background:#1D3A25;color:#F4EEDC;font-size:28px;box-shadow:" + RING + ";cursor:pointer;z-index:2147483646;display:grid;place-items:center;transition:transform .12s ease-out,filter .12s;-webkit-tap-highlight-color:transparent;touch-action:manipulation";
  var frame = document.createElement("iframe");
  frame.id = "botbhai-chat"; frame.title = "Chat"; frame.allow = "microphone";
  frame.style.cssText = "position:fixed;right:18px;bottom:88px;width:min(380px,calc(100vw - 36px));height:min(600px,calc(100vh - 120px));height:min(600px,calc(100dvh - 120px));border:0;border-radius:16px;box-shadow:0 12px 40px rgba(29,58,37,.28);z-index:2147483647;display:none;background:#fff";
  function chatUrl() {
    return base + "index.html?embed=1&client=" + encodeURIComponent(client) + "&niche=" + encodeURIComponent(niche) +
      (/^https:\/\//.test(privacy) ? "&privacy=" + encodeURIComponent(privacy) : "");
  }
  function isOpen() { return frame.style.display !== "none"; }
  function setOpen(open) {
    if (open && !frame.getAttribute("src")) frame.src = chatUrl(); // first tap: only now does the chat page download
    frame.style.display = open ? "block" : "none";
    btn.setAttribute("aria-expanded", String(open)); btn.setAttribute("aria-label", open ? "Close chat" : "Chat with us");
    btn.innerHTML = open ? CLOSE : CHAT;
    if (open) frame.focus(); else btn.focus();
  }
  btn.onclick = function () { setOpen(!isOpen()); };
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && isOpen()) setOpen(false); });
  window.addEventListener("message", function (e) { if (e.origin === origin && e.source === frame.contentWindow && e.data && e.data.botbhai === "close" && isOpen()) setOpen(false); });
  // Press feedback (Kalpa tap rule): a small press-in, or a short brighten when the visitor asks for less motion.
  function press(on) { if (calm) btn.style.filter = on ? "brightness(1.25)" : ""; else btn.style.transform = on ? "scale(.92)" : ""; }
  btn.addEventListener("pointerdown", function () { press(true); });
  ["pointerup", "pointerleave", "pointercancel"].forEach(function (t) { btn.addEventListener(t, function () { press(false); }); });
  // Visible keyboard focus ring without a stylesheet: an outer ring while focused from the keyboard.
  btn.addEventListener("focus", function () { var kb = true; try { kb = btn.matches(":focus-visible"); } catch (e) {} if (kb) btn.style.boxShadow = RING + ",0 0 0 6px #F4EEDC,0 0 0 8px #1D3A25"; });
  btn.addEventListener("blur", function () { btn.style.boxShadow = RING; });
  document.body.appendChild(frame); document.body.appendChild(btn);
})();
