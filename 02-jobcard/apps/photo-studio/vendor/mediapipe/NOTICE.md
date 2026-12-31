# MediaPipe Tasks Vision (vendored, unmodified)

Apache License 2.0 (full text in `LICENSE`). Copied without changes so the app needs no outside request; only the
`//# sourceMappingURL` comment was removed from `vision_bundle.mjs`.

| File | From | Version / date read | SHA-256 |
|---|---|---|---|
| `vision_bundle.mjs` | npm `@mediapipe/tasks-vision` (licence field: Apache-2.0) | 0.10.35 (27 Apr 2026) | 904ebb3791401ac23c4b20be4612252e1340165bc0fb914c390f7bc7c92ce672 |
| `wasm/vision_wasm_internal.js` | same package | 0.10.35 | e7fd9858e8e8f221d9b96eddc11f8e077f263e0b7bbd79d3cbe882b134274f8c |
| `wasm/vision_wasm_internal.wasm` | same package (SIMD build only; no-SIMD browsers fall back to manual fitting) | 0.10.35 | 6a5c64584c2ab61c763b6e204afbdbc7ce1caf7f5216187322bca8df94f646bc |
| `face_landmarker.task` | storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/ ; model card and licence (apache-2.0): huggingface.co/litert-community/MediaPipe-FaceLandmarker, linked from Google's Face Landmarker guide | read 23 Dec 2026 | 64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff |
| `selfie_segmenter.tflite` | storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/ ; model card and licence (apache-2.0): huggingface.co/litert-community/MediaPipe-ImageSegmenter-Selfie-Square | read 23 Dec 2026 | 191ac9529ae506ee0beefa6b2c945a172dab9d07d1e802a290a4e4038226658b |

Same byte sizes on Google's bucket and the Hugging Face model repos (3,758,596 and 249,537 bytes).
Upgrading: replace all files from one release together, update this table, and bump `CACHE` in `../../sw.js`.
