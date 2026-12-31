(() => {
  const API = "/.netlify/functions/voice-call";
  const $ = (id) => document.getElementById(id);
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;

  let active = false;
  let seconds = 0;
  let timerId = null;
  let rec = null;
  let history = [];
  const sessionId = "vc-" + (window.crypto && window.crypto.randomUUID ? window.crypto.randomUUID() : Date.now().toString(36));

  const LOCALE = { en: "en-IN", te: "te-IN", hi: "hi-IN", "te-latn": "en-IN", "hi-latn": "en-IN" };

  function setStatus(txt) { $("status").textContent = txt; }

  function addBubble(role, text) {
    const div = document.createElement("div");
    div.className = "bubble " + (role === "user" ? "user" : "ai");
    div.textContent = text;
    const log = $("log");
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
  }

  let currentAudio = null;

  function speak(text, lang, audioWavBase64) {
    if (currentAudio) { try { currentAudio.pause(); } catch {} currentAudio = null; }
    if (audioWavBase64) {
      try {
        const audio = new Audio("data:audio/wav;base64," + audioWavBase64);
        currentAudio = audio;
        audio.onplay = () => setStatus("AI speaking (Neural)…");
        audio.onended = () => { if (active) setStatus("Listening ready"); };
        audio.onerror = () => speakBrowser(text, lang);
        const p = audio.play();
        if (p && typeof p.catch === "function") p.catch(() => speakBrowser(text, lang));
        return;
      } catch {
        // fall through to device speechSynthesis
      }
    }
    speakBrowser(text, lang);
  }

  function speakBrowser(text, lang) {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = LOCALE[lang] || "en-IN";
    u.rate = 1.0;
    u.onstart = () => setStatus("AI speaking…");
    u.onend = () => { if (active) setStatus("Listening ready"); };
    window.speechSynthesis.speak(u);
  }

  async function sendTurn(payload) {
    setStatus("Thinking…");
    try {
      const res = await fetch(API, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "turn",
          sessionId,
          lang: $("lang").value,
          business: $("biz").value,
          history: history.slice(-6),
          ...payload,
        }),
      });
      const data = await res.json();
      if (!data.ok) {
        setStatus(data.error || "Try speaking again");
        return;
      }
      if (data.transcript && !payload.alreadyShown) addBubble("user", data.transcript);
      addBubble("ai", data.reply);
      history.push({ role: "user", content: data.transcript }, { role: "assistant", content: data.reply });
      if (data.hints && data.hints.phone && !$("lPhone").value) $("lPhone").value = data.hints.phone;
      if (data.hints && data.hints.email && !$("lEmail").value) $("lEmail").value = data.hints.email;
      speak(data.reply, data.lang, data.audioWavBase64 || "");
    } catch {
      setStatus("Network busy, try again");
    }
  }

  function listenOnce() {
    if (!active) return;
    if (SpeechRec) {
      if (rec) { try { rec.stop(); } catch {} }
      rec = new SpeechRec();
      rec.lang = LOCALE[$("lang").value] || "en-IN";
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      rec.onstart = () => setStatus("Listening…");
      rec.onerror = () => setStatus("Tap to Speak again");
      rec.onresult = (ev) => {
        const text = ev.results?.[0]?.[0]?.transcript || "";
        if (text) {
          addBubble("user", text);
          sendTurn({ transcript: text, alreadyShown: true });
        }
      };
      rec.start();
      return;
    }
    recordFallback();
  }

  async function recordFallback() {
    if (!navigator.mediaDevices || !window.MediaRecorder) {
      setStatus("Use the text box below");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      const chunks = [];
      mr.ondataavailable = (e) => { if (e.data.size > 0) chunks.push(e.data); };
      mr.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunks, { type: mr.mimeType || "audio/webm" });
        const reader = new FileReader();
        reader.onloadend = () => {
          const b64 = String(reader.result || "").split(",")[1] || "";
          if (b64) sendTurn({ audioBase64: b64, mimeType: blob.type });
        };
        reader.readAsDataURL(blob);
      };
      setStatus("Recording (6s)…");
      mr.start();
      setTimeout(() => { if (mr.state === "recording") mr.stop(); }, 6000);
    } catch {
      setStatus("Mic blocked: use the text box");
    }
  }

  function startCall() {
    active = true;
    seconds = 0;
    history = [];
    $("log").innerHTML = "";
    $("orb").classList.add("live");
    $("btnCall").hidden = true;
    $("btnTalk").hidden = false;
    $("btnEnd").hidden = false;
    timerId = setInterval(() => {
      seconds += 1;
      const m = String(Math.floor(seconds / 60)).padStart(2, "0");
      const s = String(seconds % 60).padStart(2, "0");
      $("timer").textContent = `${m}:${s}`;
    }, 1000);
    const greet = "Namaste! You are speaking with Kalpa AI. How can I help your business today?";
    addBubble("ai", greet);
    speak(greet, $("lang").value || "en");
  }

  function endCall() {
    active = false;
    clearInterval(timerId);
    if (rec) { try { rec.stop(); } catch {} }
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    $("orb").classList.remove("live");
    $("btnCall").hidden = false;
    $("btnTalk").hidden = true;
    $("btnEnd").hidden = true;
    setStatus("Call ended");
  }

  $("btnCall").addEventListener("click", startCall);
  $("btnTalk").addEventListener("click", listenOnce);
  $("btnEnd").addEventListener("click", endCall);

  $("typeForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const val = $("typeIn").value.trim();
    if (!val) return;
    if (!active) startCall();
    $("typeIn").value = "";
    addBubble("user", val);
    sendTurn({ transcript: val, alreadyShown: true });
  });

  $("leadForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    $("leadMsg").textContent = "Saving…";
    const summary = history.slice(-4).map((m) => `${m.role}: ${m.content}`).join(" | ");
    try {
      const res = await fetch(API, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "lead",
          name: $("lName").value,
          email: $("lEmail").value,
          phone: $("lPhone").value,
          need: $("lNeed").value,
          bestTime: $("lTime").value,
          product: $("biz").value,
          business: $("biz").value,
          consent: $("lConsent").checked,
          summary,
        }),
      });
      const data = await res.json();
      $("leadMsg").textContent = data.ok ? data.message : (data.error || "Could not save. Please check the fields.");
      if (data.ok) $("leadForm").reset();
    } catch {
      $("leadMsg").textContent = "We could not send your enquiry. Please check your internet and try again, or write to hustlerlobo29@gmail.com.";
    }
  });
})();
