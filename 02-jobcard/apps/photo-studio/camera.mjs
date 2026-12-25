// Kalpa Photo Studio: live camera guide (25 Dec 2026). Opens the camera in the page, draws the oval where the head should
// go, says one thing to change at a time (guide.mjs), and takes the photo by itself once the face has been right for a
// moment. Nothing leaves the phone: frames are read by the on-device finder and dropped. If the camera or the finder can't
// start, the guide closes and the phone's own camera opens instead, so nobody is stuck.
import { frameTip, steady, TIPS, FRAME } from './guide.mjs';
import { loadVideoFinder } from './vision.mjs';

const $ = id => document.getElementById(id);
const EVERY_MS = 180;

let stream = null, facing = 'user', timer = 0, running = false, onPhoto = null, smileOk = false, lastTs = 0;

function stop() {
  running = false; clearTimeout(timer);
  if (stream) stream.getTracks().forEach(t => t.stop());
  stream = null; $('liveVideo').srcObject = null;
}

function close() { stop(); const d = $('live'); if (d.open) d.close(); }

function fallback(why) {
  close();
  $('fileErr').textContent = why; $('fileErr').hidden = false;
  $('camera').click();
}

// The oval sits where FRAME wants the head: centred, the middle of the allowed size, below the top margin.
function drawGuide(w, h, r) {
  const svg = $('liveOverlay');
  svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
  const hh = h * (FRAME.headMin + FRAME.headMax) / 2, ww = hh * 0.72, cy = h * FRAME.top + hh / 2 + h * 0.06;
  const oval = $('liveOval');
  oval.setAttribute('cx', w / 2); oval.setAttribute('cy', cy); oval.setAttribute('rx', ww / 2); oval.setAttribute('ry', hh / 2);
  oval.classList.toggle('good', !!(r && r.ok));
  const arrow = $('liveArrow');
  if (r && r.arrow) {
    const x = w / 2 + (r.arrow === 'left' ? -1 : 1) * ww * 0.85, d = r.arrow === 'left' ? -1 : 1, s = w * 0.05;
    arrow.setAttribute('d', `M${x - d * s} ${cy - s}L${x} ${cy}L${x - d * s} ${cy + s}`);
    arrow.removeAttribute('hidden');
  } else arrow.setAttribute('hidden', '');
}

async function take() {
  const v = $('liveVideo');
  if (!v.videoWidth) return;
  const c = document.createElement('canvas'); c.width = v.videoWidth; c.height = v.videoHeight;
  c.getContext('2d').drawImage(v, 0, 0);   // the real, unmirrored frame
  $('live').classList.add('flash');
  const blob = await new Promise(res => c.toBlob(res, 'image/jpeg', 0.95));
  close(); $('live').classList.remove('flash');
  if (blob && onPhoto) onPhoto(new File([blob], 'camera.jpg', { type: 'image/jpeg', lastModified: Date.now() }));
}

async function start() {
  stop();
  const v = $('liveVideo');
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: facing, width: { ideal: 1920 }, height: { ideal: 2560 } } });
  } catch (e) {
    return fallback(e && e.name === 'NotAllowedError'
      ? 'The camera was not allowed, so the phone camera opens instead. You can allow it in the browser settings and try again.'
      : 'The live guide could not open the camera, so the phone camera opens instead.');
  }
  v.srcObject = stream; v.classList.toggle('mirror', facing === 'user'); $('liveOverlay').classList.toggle('mirror', facing === 'user');
  try { await v.play(); } catch { /* autoplay with muted + playsinline is allowed; a second tap on Take photo still works */ }
  $('liveTip').textContent = 'Starting the face guide…';
  let finder;
  try { finder = await loadVideoFinder(); } catch { finder = null; }
  if (!finder) { $('liveTip').textContent = 'The face guide cannot run on this browser. Line your face up with the oval and tap Take photo.'; drawGuide(v.videoWidth || 3, v.videoHeight || 4, null); return; }
  running = true;
  const good = steady();
  const tick = () => {
    if (!running) return;
    if (v.readyState >= 2 && v.videoWidth) {
      const ts = Math.max(lastTs + 1, performance.now()); lastTs = ts;
      let r;
      try {
        const out = finder.detectForVideo(v, ts);
        const faces = (out.faceLandmarks || []).map((landmarks, i) => ({ landmarks, blend: out.faceBlendshapes?.[i]?.categories || null }));
        r = frameTip(faces, v.videoWidth, v.videoHeight, { smileOk });
      } catch { r = { tip: 'none', ok: false, head: null }; }
      drawGuide(v.videoWidth, v.videoHeight, r);
      $('liveTip').textContent = TIPS[r.tip];
      $('liveTip').className = r.ok ? 'live-tip good' : 'live-tip';
      if (good(r.ok)) { running = false; take(); return; }
    }
    timer = setTimeout(tick, EVERY_MS);
  };
  tick();
}

/** Opens the guide. cb(File) gets the photo. spec: the chosen rule (smile_ok matters for the mouth tip). */
export function openLive(cb, spec) {
  onPhoto = cb; smileOk = !!(spec && spec.smile_ok);
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof HTMLDialogElement !== 'function') {
    return fallback('This browser has no live camera, so the phone camera opens instead.');
  }
  $('fileErr').hidden = true;
  $('live').showModal();
  start();
}

export function wireLive() {
  $('liveShot').addEventListener('click', () => { running = false; take(); });
  $('liveFlip').addEventListener('click', () => { facing = facing === 'user' ? 'environment' : 'user'; start(); });
  $('liveClose').addEventListener('click', close);
  $('live').addEventListener('close', stop);
  $('live').addEventListener('cancel', stop);
  document.addEventListener('visibilitychange', () => { if (document.hidden) close(); });
}
