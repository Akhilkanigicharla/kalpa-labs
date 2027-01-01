// Pad styles, kept inside the pad's shadow root so the host page can't restyle (or read through CSS) the keys,
// and the pad can't break the page. Theme with the --pv-* custom properties or the `theme` option.
export const CSS = `
:host{all:initial;display:block;contain:content;font-family:var(--pv-font,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif);color:var(--pv-fg,#1E2A1F);-webkit-tap-highlight-color:transparent}
*{box-sizing:border-box}
.pv{width:100%;max-width:var(--pv-width,340px);margin:0 auto;display:flex;flex-direction:column;gap:12px}
.pv-title{margin:0;font-size:1.05rem;font-weight:600;text-align:center}
.pv-dots{display:flex;justify-content:center;gap:10px;min-height:16px}
.pv-dot{width:14px;height:14px;border-radius:50%;border:2px solid var(--pv-accent,#2F6A3A);background:transparent}
.pv-dot.on{background:var(--pv-accent,#2F6A3A)}
.pv-stage{position:relative;width:100%;aspect-ratio:3/4;border-radius:var(--pv-radius,14px);overflow:hidden;background:var(--pv-pad-bg,#FCFAF4);border:1px solid var(--pv-border,#DCD5C3)}
.pv-stage.large{aspect-ratio:auto;min-height:calc(4 * 84px)}
.pv-img{position:absolute;inset:0;width:100%;height:100%;object-fit:fill;pointer-events:none;user-select:none;-webkit-user-drag:none}
.pv-grid{position:absolute;inset:0;display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:repeat(4,1fr)}
.pv-key{appearance:none;border:0;margin:0;padding:0;min-height:60px;min-width:60px;background:transparent;color:inherit;font:inherit;cursor:pointer;touch-action:manipulation;border-radius:0}
.large .pv-key{min-height:84px}
.pv-key:focus-visible{outline:3px solid var(--pv-focus,#C38E12);outline-offset:-3px}
.pv-key:disabled{cursor:default}
.blank .pv-digit{background:var(--pv-key-bg,#F2EEE3);border:1px solid var(--pv-border,#DCD5C3)}
.pv-fn{background:var(--pv-fn-bg,#E9E3D3);color:var(--pv-fn-fg,#1E2A1F);font-weight:600;font-size:.95rem}
.pv-busy .pv-digit{cursor:progress}
.pv-flash{animation:pvflash .18s ease-out}
@keyframes pvflash{from{background:color-mix(in srgb,var(--pv-accent,#2F6A3A) 18%,transparent)}to{background:transparent}}
.pv-msg{margin:0;min-height:1.3em;text-align:center;font-size:.95rem;color:var(--pv-muted,#5A6152)}
.pv-msg.bad{color:var(--pv-bad,#B13A2D)}
.pv-panel{display:flex;flex-direction:column;gap:10px;align-items:center;text-align:center}
.pv-btn{appearance:none;font:inherit;font-weight:600;min-height:48px;min-width:48px;padding:10px 18px;border-radius:var(--pv-radius,14px);border:1px solid var(--pv-accent,#2F6A3A);background:var(--pv-accent,#2F6A3A);color:var(--pv-accent-fg,#fff);cursor:pointer}
.pv-alt{align-self:center;min-height:44px;font-weight:500;border:0;text-decoration:underline}
.pv-btn.ghost{background:transparent;color:var(--pv-accent,#2F6A3A)}
.pv-btn:focus-visible{outline:3px solid var(--pv-focus,#C38E12);outline-offset:2px}
.pv-row{display:flex;gap:10px;flex-wrap:wrap;justify-content:center}
.pv-qr{width:min(240px,80%);background:#fff;padding:8px;border-radius:8px}
.pv-qr svg{display:block;width:100%;height:auto}
.pv-sas{width:220px;height:64px}
.pv-skel{position:absolute;inset:0;background:linear-gradient(90deg,transparent,color-mix(in srgb,var(--pv-fg,#1E2A1F) 6%,transparent),transparent);background-size:200% 100%;animation:pvskel 1.2s linear infinite}
@keyframes pvskel{from{background-position:200% 0}to{background-position:-200% 0}}
.pv-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
[hidden]{display:none!important}
@media (prefers-color-scheme:dark){:host{color:var(--pv-fg,#ECE7D8)}.pv-stage{background:var(--pv-pad-bg,#16231A);border-color:var(--pv-border,#2A3A2D)}.pv-fn{background:var(--pv-fn-bg,#1D2C21);color:var(--pv-fn-fg,#ECE7D8)}.blank .pv-digit{background:var(--pv-key-bg,#1D2C21);border-color:var(--pv-border,#2A3A2D)}.pv-msg{color:var(--pv-muted,#A8B39B)}}
@media (prefers-reduced-motion:reduce){.pv-flash,.pv-skel{animation:none}}
:host(.pv-reduced) .pv-flash,:host(.pv-reduced) .pv-skel{animation:none}
`;
