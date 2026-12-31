// One frame of the video at time t. Used by the live preview (requestAnimationFrame) and by the exporter (frame by frame), so
// what the buyer sees while editing is exactly what the MP4 holds. The canvas factory and Path2D are passed in, so the same
// code runs in node tests with a recording fake context.

import { sceneAt, appear as baseAppear } from "../story/compile.js";
import { clamp01 } from "../geo/project.js";
import { THEMES, paperTexture } from "./paper.js";
import { drawMap } from "./map.js";
import { drawPins, drawRoutes } from "./marks.js";
import { drawCard, drawNumber, drawStamp, drawSubtitle, drawLegend, drawFooter } from "./text.js";

export const DATA_CREDIT = "Data: World Bank WDI (CC BY 4.0)";

export function credits(story) {
  const live = story.scenes.some((s) => (s.number && s.number.live) || (s.choropleth && Object.keys(s.choropleth.values || {}).length));
  const years = new Set();
  for (const s of story.scenes) {
    if (s.number && s.number.live && s.number.live.year) years.add(s.number.live.year);
    if (s.choropleth && s.choropleth.year) years.add(s.choropleth.year);
  }
  const data = live ? `${DATA_CREDIT}${years.size ? ", " + [...years].sort().join(", ") : ""}` : "";
  const found = Object.keys(story.places || {}).length ? "Places: © OpenStreetMap contributors" : "";
  return [story.credit, data, found].filter(Boolean).join(" · ");
}

export function createRenderer({ world, makePath, makeCanvas }) {
  let paper = null, paperKey = "";
  return function render(ctx, compiled, t, { W, H, watermark = true }) {
    const story = compiled.story, theme = THEMES[story.style] || THEMES.atlas, u = Math.min(W, H) / 100;
    const key = `${W}x${H}:${story.style}`;
    if (key !== paperKey) { paper = makeCanvas ? paperTexture(makeCanvas, W, H, theme) : null; paperKey = key; }
    const { s, local } = sceneAt(compiled, t);
    const last = s.index === compiled.scenes.length - 1;
    // elements fade in at their time and out over the scene's last 0.35 s (except the final scene, which holds)
    const out = last ? 1 : 1 - clamp01((local - (s.duration - 0.35)) / 0.35);
    const appear = (l, at, len) => baseAppear(l, at, len) * out;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (paper) ctx.drawImage(paper, 0, 0);
    else { ctx.fillStyle = theme.paper; ctx.fillRect(0, 0, W, H); }
    const cam = s.cam(local);
    const tr = drawMap(ctx, { world, cam, W, H, theme, makePath, scene: s, local, appear: baseAppear });
    drawRoutes(ctx, { routes: s.routes, t: tr, cam, theme, u, local });
    drawPins(ctx, { pins: s.pins, t: tr, cam, theme, u, local, appear });
    if (s.choropleth && Object.keys(s.choropleth.values).length) drawLegend(ctx, { ch: s.choropleth, story, W, H, u, theme, alpha: baseAppear(local, 0.3, 0.8) });
    if (s.card) drawCard(ctx, { card: s.card, local, W, H, u, theme, appear });
    if (s.number) drawNumber(ctx, { number: s.number, local, W, H, u, theme, appear });
    if (s.stamp) drawStamp(ctx, { stamp: s.stamp, local, W, H, u, theme, appear });
    if (s.subtitle) drawSubtitle(ctx, { text: s.subtitle, local, dur: s.duration, W, H, u, theme });
    drawFooter(ctx, { credit: credits(story), watermark, W, H, u, theme });
    return { scene: s.index, local };
  };
}
