// Flags (flag-icons, MIT) drawn once to a small canvas, so the export never waits for one. Unknown codes simply show no flag.
const memo = new Map(),
  done = new Map();
export const flagNow = (cc) => done.get(cc) || null;
export function decodeFlag(cc, load) {
  if (!/^[A-Z]{2}$/.test(cc)) return Promise.resolve(null);
  if (!memo.has(cc))
    memo.set(
      cc,
      (async () => {
        const svg = await load();
        if (!svg) return null;
        const img = new Image();
        img.decoding = "async";
        img.width = 160;
        img.height = 120;
        img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
        await img.decode();
        const c = document.createElement("canvas");
        c.width = 160;
        c.height = 120;
        c.getContext("2d").drawImage(img, 0, 0, 160, 120);
        done.set(cc, c);
        return c;
      })().catch(() => {
        memo.delete(cc);
        return null;
      }),
    );
  return memo.get(cc);
}
let names;
export const country = (cc) => {
  try {
    names ||= new Intl.DisplayNames(["en"], { type: "region" });
    return cc ? names.of(cc) : "";
  } catch {
    return cc;
  }
};
