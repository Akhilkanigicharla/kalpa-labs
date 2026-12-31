(() => {
  const CITIES = [
    { id: "hyd", name: "Hyderabad", lat: 17.385, lon: 78.4867 },
    { id: "goa", name: "Goa", lat: 15.2993, lon: 74.124 },
    { id: "vja", name: "Vijayawada", lat: 16.5062, lon: 80.648 },
    { id: "tpt", name: "Tirupati", lat: 13.6288, lon: 79.4192 },
    { id: "blr", name: "Bengaluru", lat: 12.9716, lon: 77.5946 },
    { id: "maa", name: "Chennai", lat: 13.0827, lon: 80.2707 },
    { id: "bom", name: "Mumbai", lat: 19.076, lon: 72.8777 },
    { id: "del", name: "New Delhi", lat: 28.6139, lon: 77.209 },
    { id: "dxb", name: "Dubai", lat: 25.2048, lon: 55.2708 },
    { id: "sin", name: "Singapore", lat: 1.3521, lon: 103.8198 },
    { id: "lon", name: "London", lat: 51.5072, lon: -0.1276 },
    { id: "nyc", name: "New York", lat: 40.7128, lon: -74.006 },
  ];
  const ICONS = { plane: "✈️", car: "🚗", train: "🚂", ship: "🚢" };
  const $ = (id) => document.getElementById(id);
  const canvas = $("rcanvas");
  const ctx = canvas.getContext("2d");
  let rafId = 0;

  function haversineKm(a, b) {
    const R = 6371, rad = Math.PI / 180;
    const dLat = (b.lat - a.lat) * rad, dLon = (b.lon - a.lon) * rad;
    const x = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2;
    return Math.round(2 * R * Math.atan2(Math.sqrt(x), Math.sqrt(1 - x)));
  }

  function populate() {
    for (const sel of [$("rFrom"), $("rTo")]) {
      CITIES.forEach((c) => {
        const o = document.createElement("option");
        o.value = c.id;
        o.textContent = c.name;
        sel.appendChild(o);
      });
    }
    $("rFrom").value = "hyd";
    $("rTo").value = "goa";
  }

  function getCities() {
    const a = CITIES.find((c) => c.id === $("rFrom").value) || CITIES[0];
    const b = CITIES.find((c) => c.id === $("rTo").value) || CITIES[1];
    return [a, b];
  }

  function drawFrame(progress) {
    const [a, b] = getCities();
    const dark = $("rTheme").value === "night";
    const mode = $("rMode").value;
    const totalKm = haversineKm(a, b);
    const W = canvas.width, H = canvas.height;

    // Background map grid
    ctx.fillStyle = dark ? "#0b1220" : "#f5efe1";
    ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = dark ? "rgba(148,163,184,0.14)" : "rgba(120,93,58,0.16)";
    ctx.lineWidth = 1;
    for (let x = 0; x < W; x += 54) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y < H; y += 54) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }

    // Project A -> B cleanly inside safe margins
    const dx = b.lon - a.lon || 0.1, dy = a.lat - b.lat || 0.1;
    const scale = Math.min(260 / Math.max(Math.abs(dx), 2), 360 / Math.max(Math.abs(dy), 2));
    const midX = W / 2, midY = H / 2 + 20;
    const ax = midX - (dx * scale) / 2, ay = midY - (dy * scale) / 2;
    const bx = midX + (dx * scale) / 2, by = midY + (dy * scale) / 2;
    const cx = (ax + bx) / 2, cy = (ay + by) / 2 - (mode === "plane" ? 110 : 35);

    // Quadratic bezier point
    const pt = (t) => ({
      x: (1 - t) ** 2 * ax + 2 * (1 - t) * t * cx + t ** 2 * bx,
      y: (1 - t) ** 2 * ay + 2 * (1 - t) * t * cy + t ** 2 * by,
    });

    // Dashed full track
    ctx.setLineDash([8, 8]);
    ctx.strokeStyle = dark ? "rgba(248,250,252,0.28)" : "rgba(15,23,42,0.25)";
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.quadraticCurveTo(cx, cy, bx, by);
    ctx.stroke();
    ctx.setLineDash([]);

    // Animated traveled route
    ctx.strokeStyle = dark ? "#f59e0b" : "#b91c1c";
    ctx.lineWidth = 7;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    const steps = 60;
    for (let i = 1; i <= Math.floor(steps * progress); i++) {
      const p = pt(i / steps);
      ctx.lineTo(p.x, p.y);
    }
    const cur = pt(progress);
    ctx.lineTo(cur.x, cur.y);
    ctx.stroke();

    // Pins for A and B
    for (const [px, py, label, col] of [[ax, ay, a.name, "#16a34a"], [bx, by, b.name, "#dc2626"]]) {
      ctx.fillStyle = col;
      ctx.beginPath(); ctx.arc(px, py, 10, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = dark ? "#f8fafc" : "#0f172a";
      ctx.font = "700 22px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(label, px, py + 34);
    }

    // Moving vehicle marker
    ctx.font = "36px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(ICONS[mode] || "✈️", cur.x, cur.y);

    // Top title card + live km counter
    ctx.fillStyle = dark ? "rgba(15,23,42,0.88)" : "rgba(255,255,255,0.92)";
    ctx.fillRect(32, 40, W - 64, 126);
    ctx.fillStyle = dark ? "#f59e0b" : "#b45309";
    ctx.font = "800 18px system-ui, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText("KALPA ROUTE MOVIE", 52, 72);
    ctx.fillStyle = dark ? "#f8fafc" : "#0f172a";
    ctx.font = "800 30px system-ui, sans-serif";
    ctx.fillText($("rTitle").value || `${a.name} → ${b.name}`, 52, 114);
    ctx.fillStyle = dark ? "#cbd5e1" : "#475569";
    ctx.font = "700 22px system-ui, sans-serif";
    ctx.fillText(`${Math.round(totalKm * progress).toLocaleString()} / ${totalKm.toLocaleString()} km`, 52, 148);
  }

  function animate(onDone) {
    cancelAnimationFrame(rafId);
    const durMs = Math.max(4, Math.min(20, Number($("rDur").value) || 8)) * 1000;
    const t0 = performance.now();
    function tick(now) {
      const p = Math.min(1, (now - t0) / durMs);
      drawFrame(p);
      if (p < 1) { rafId = requestAnimationFrame(tick); } else if (onDone) { onDone(); }
    }
    rafId = requestAnimationFrame(tick);
  }

  function recordVideo() {
    if (!canvas.captureStream || !window.MediaRecorder) {
      $("rStatus").textContent = "Recording not supported in this browser — try Chrome.";
      return;
    }
    const stream = canvas.captureStream(30);
    const rec = new MediaRecorder(stream, { mimeType: "video/webm" });
    const chunks = [];
    rec.ondataavailable = (e) => { if (e.data.size > 0) chunks.push(e.data); };
    rec.onstop = () => {
      const blob = new Blob(chunks, { type: "video/webm" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "kalpa-route-movie.webm";
      a.click();
      $("rStatus").textContent = "Video downloaded (kalpa-route-movie.webm)";
    };
    $("rStatus").textContent = "Recording route animation…";
    rec.start();
    animate(() => { if (rec.state === "recording") rec.stop(); });
  }

  populate();
  drawFrame(0.65);
  $("rPlay").addEventListener("click", () => { $("rStatus").textContent = "Playing…"; animate(() => { $("rStatus").textContent = "Done"; }); });
  $("rRecord").addEventListener("click", recordVideo);
  for (const id of ["rFrom", "rTo", "rMode", "rTheme", "rTitle"]) {
    $(id).addEventListener("change", () => {
      const [a, b] = getCities();
      if (id === "rFrom" || id === "rTo") $("rTitle").value = `${a.name} to ${b.name}`;
      drawFrame(0.65);
    });
  }
})();
