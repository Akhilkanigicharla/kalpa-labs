// On-device face finder and person mask (MediaPipe Tasks Vision, Apache-2.0, vendored in vendor/mediapipe).
// Loaded only when a photo is chosen; the files come from this site (CSP connect-src 'self'), and the photo never leaves
// the phone. Any failure (old browser without WebAssembly SIMD, low memory) returns null and the app falls back to
// fitting the box by hand.

const BASE = new URL('./vendor/mediapipe/', import.meta.url).href;
const MAX_SIDE = 1024; // analyse a copy no bigger than this; landmarks are scaled back

let loading = null;
export function loadVision() {
  if (!loading) {
    loading = (async () => {
      const mp = await import('./vendor/mediapipe/vision_bundle.mjs');
      // SIMD build only (every phone browser since 2023); FilesetResolver would ask for a no-SIMD file we do not ship.
      const files = { wasmLoaderPath: `${BASE}wasm/vision_wasm_internal.js`, wasmBinaryPath: `${BASE}wasm/vision_wasm_internal.wasm` };
      const face = await mp.FaceLandmarker.createFromOptions(files, {
        baseOptions: { modelAssetPath: `${BASE}face_landmarker.task`, delegate: 'CPU' },
        runningMode: 'IMAGE', numFaces: 3, outputFaceBlendshapes: true,
      });
      const seg = await mp.ImageSegmenter.createFromOptions(files, {
        baseOptions: { modelAssetPath: `${BASE}selfie_segmenter.tflite`, delegate: 'CPU' },
        runningMode: 'IMAGE', outputConfidenceMasks: true, outputCategoryMask: false,
      });
      return { face, seg };
    })();
    loading.catch(() => { loading = null; }); // a later photo may try again
  }
  return loading;
}

function shrink(src, w, h) {
  const k = Math.min(1, MAX_SIDE / Math.max(w, h));
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w * k)); c.height = Math.max(1, Math.round(h * k));
  c.getContext('2d').drawImage(src, 0, 0, c.width, c.height);
  return c;
}

// Returns null when the finder cannot run, else
// { faces: [{ landmarks (normalised 0..1), blend }], mask: { conf: Float32Array, w, h } | null, small: canvas, ms }
export async function analyse(src, w, h) {
  let v;
  try { v = await loadVision(); } catch { return null; }
  const small = shrink(src, w, h), t0 = performance.now();
  let faces = [], mask = null;
  try {
    const r = v.face.detect(small);
    faces = (r.faceLandmarks || []).map((landmarks, i) => ({ landmarks, blend: r.faceBlendshapes?.[i]?.categories || null }));
  } catch { return null; }
  const t1 = performance.now();
  try {
    const s = v.seg.segment(small);
    const m = s.confidenceMasks?.[0];
    if (m) { mask = { conf: m.getAsFloat32Array().slice(), w: m.width, h: m.height }; }
    s.close?.();
  } catch { mask = null; }
  return { faces, mask, small, ms: { face: Math.round(t1 - t0), seg: Math.round(performance.now() - t1) } };
}

// The live camera guide (camera.mjs) uses its own finder in VIDEO mode: faster per frame, and it keeps the photo finder
// above free for the photo itself. Same files, same CSP; null if it can't start (then the guide offers the plain camera).
let videoLoading = null;
export function loadVideoFinder() {
  if (!videoLoading) {
    videoLoading = (async () => {
      const mp = await import('./vendor/mediapipe/vision_bundle.mjs');
      const files = { wasmLoaderPath: `${BASE}wasm/vision_wasm_internal.js`, wasmBinaryPath: `${BASE}wasm/vision_wasm_internal.wasm` };
      return mp.FaceLandmarker.createFromOptions(files, {
        baseOptions: { modelAssetPath: `${BASE}face_landmarker.task`, delegate: 'CPU' },
        runningMode: 'VIDEO', numFaces: 2, outputFaceBlendshapes: true,
      });
    })();
    videoLoading.catch(() => { videoLoading = null; });
  }
  return videoLoading;
}
