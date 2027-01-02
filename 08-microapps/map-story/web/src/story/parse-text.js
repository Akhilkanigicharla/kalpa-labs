// "Type your story": one line per scene, turned into a story the editor can refine. No AI, so it is instant, private and
// predictable. Line forms (place names as in the editor: a country, an Indian state or a city):
//   India: In 1930 the British taxed salt.            camera flies to India, India lights up (a town gets a pin), subtitle
//   Gujarat (1930): Gandhi set out on foot.           same, plus an ink stamp "1930"
//   Sabarmati Ashram -> Dandi: 385 km in 24 days.     a route (also → or =>) with pins at both ends
//   They reached the sea on 5 April.                  no colon: subtitle only, the camera stays
// Narrative order follows Amini et al. (CHI 2015): the first line sets the scene, so it starts from the whole world.

import { LIMITS, clean, newId } from "./schema.js";

const ARROW = /\s*(?:->|→|=>)\s*/;
const READ_CPS = 12; // comfortable reading speed (Kruger et al. 2022 found comprehension falling from 12 cps upward)

export const durationFor = (text) => Math.round(Math.min(8, Math.max(3, (text || "").length / READ_CPS + 1)) * 10) / 10;

// A title from the story itself: "Hyderabad to Leh" for a trip, else the first line's place.
function titleOf(scenes, lines) {
  const trips = scenes.flatMap((s) => s.routes || []);
  if (trips.length && scenes[0].routes) return `${trips[0].from} to ${trips[trips.length - 1].to}`.slice(0, LIMITS.title);
  return (lines[0] || "My story").replace(/:.*/, "").slice(0, LIMITS.title);
}

export function parseText(text, { title = "", lang = "en", aspect = "9:16", isRegion = () => true } = {}) {
  const lines = String(text || "").split(/\r?\n/).map((l) => l.trim()).filter(Boolean).slice(0, LIMITS.scenes);
  let focus = "world";
  const scenes = lines.map((line) => {
    const colon = line.indexOf(":");
    const head = colon > 0 && colon <= 80 ? line.slice(0, colon).trim() : "";
    const subtitle = (head ? line.slice(colon + 1) : line).trim().slice(0, LIMITS.subtitle);
    const sc = { id: newId(), duration: durationFor(subtitle), subtitle };
    if (!head) { sc.view = focus; return sc; }
    let place = head, stamp = "";
    const y = head.match(/^(.*?)\s*\(([^)]{1,12})\)\s*$/);
    if (y) { place = y[1].trim(); stamp = y[2].trim(); }
    if (ARROW.test(place)) {
      const stops = place.split(ARROW).map((s) => s.trim()).filter(Boolean).slice(0, LIMITS.stops);
      if (stops.length >= 2) {
        const from = stops[0], to = stops[stops.length - 1];
        sc.view = { from: focus, to: { fit: stops } };
        sc.routes = [{ from, to, via: stops.slice(1, -1), at: 0.6, dur: Math.max(1.5, sc.duration - 1.5), mode: "line" }];
        sc.pins = [{ place: from, at: 0.2 }, { place: to, at: Math.max(1, sc.duration - 1) }];
        focus = { fit: stops };
      }
    } else if (place) {
      sc.view = { from: focus, to: place };
      if (isRegion(place)) sc.highlight = [{ region: place, at: 0.8 }];
      else sc.pins = [{ place, at: 0.8 }];
      focus = place;
    }
    if (stamp) sc.stamp = { text: stamp, at: 0.6 };
    return sc;
  });
  return clean({ title: title || titleOf(scenes, lines), lang, aspect, scenes });
}

// The reverse, for the "Type your story" box when a story is already open: one line per scene, best effort.
export function storyToText(story) {
  const name = (v) => (typeof v === "string" ? v : v && v.around != null ? name(v.around) : v && v.fit ? v.fit.map(name).join(" -> ") : "");
  return story.scenes.map((s) => {
    const target = s.view && typeof s.view === "object" && "to" in s.view ? s.view.to : s.view;
    const r = s.routes && s.routes[0];
    let head = r ? [r.from, ...(r.via || []), r.to].map(name).join(" -> ") : name(target);
    if (head === "world") head = "";
    if (s.stamp && head) head += ` (${s.stamp.text})`;
    return head ? `${head}: ${s.subtitle || ""}` : s.subtitle || "";
  }).join("\n");
}
