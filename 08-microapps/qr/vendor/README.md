# Vendored, unmodified
- `qrcode.js`: qrcode-generator 2.0.4 by Kazuhiko Arase, MIT licence (header in the file; npm `qrcode-generator`, github.com/kazuhikoarase/qrcode-generator). Copied from the npm tarball `dist/qrcode.js` on 8 Dec 2026. "QR Code" is a registered trademark of DENSO WAVE INCORPORATED.
- Test-only (not shipped): `jsqr` 1.4.0, Apache-2.0, decodes our codes in `test/` to prove they scan.
- `jsqr.min.js`: jsQR 1.4.0 by Cosmo Wolfe, Apache-2.0 (`jsqr-LICENSE.txt`, github.com/cozmo/jsQR). npm `dist/jsQR.js` minified with esbuild 0.24.0 on 24 Dec 2026, no code changes. Shipped since 24 Dec: the designer loads it only when opened, to read each design back and say whether it scans.

# Picture codes (25 Dec 2026)
- `src/picture.js` is written by Kalpa Labs from the published halftone-QR idea (Chu et al., "Halftone QR Codes",
  ACM SIGGRAPH Asia 2013; centre sampling as described for J. C. Lucero's browser tool, Hackaday, 6 Nov 2026).
  No code was copied from either. GPL projects (amazing-qr / amzqr, GPLv3) were read about only and not used.
- `examples/coffee.jpg` and `test/fixtures/coffee-150x100.rgb`: scikit-image's "coffee" photo, CC0 (Rachel Michetti,
  courtesy of Pikolo Espresso Bar), as stated in scikit-image's `skimage.data.coffee` notes. Resized, no other change.
