// Turning a scene's camera spec into the two text boxes ("Camera shows", "Fly from") and back. Kept apart from the DOM so the
// round trip is tested in node: the editor must never lose a spec it can't show as text (a [w,s,e,n] box or {fit: [...]}
// from a template or an imported file); those stay as they are until the buyer types a new place.

export function specText(spec) {
  if (typeof spec === "string") return spec;
  if (spec && typeof spec === "object" && !Array.isArray(spec)) {
    if (spec.around != null) return specText(spec.around);
    if (Array.isArray(spec.fit)) return spec.fit.map(specText).filter(Boolean).join(" + ");
  }
  if (Array.isArray(spec)) return spec.length === 2 ? `${spec[1]}, ${spec[0]}` : "Custom area";
  return "";
}

// view -> {to, from, fly, toText, fromText}
export function splitView(view) {
  const fly = !!(view && typeof view === "object" && !Array.isArray(view) && ("to" in view || "from" in view));
  const to = fly ? view.to : view, from = fly ? view.from : null;
  return { fly, to, from, toText: specText(to), fromText: fly ? specText(from) : "" };
}

// Text typed in a box -> spec. "A + B" fits both places; empty -> world; an unchanged label keeps the original spec.
export function parseSpec(text, original) {
  const t = String(text || "").trim();
  if (original !== undefined && t === specText(original)) return original;
  if (!t) return "world";
  if (t.includes(" + ")) return { fit: t.split(" + ").map((s) => s.trim()).filter(Boolean).slice(0, 8) };
  return t.slice(0, 80);
}

export function joinView({ fly, to, from }) {
  return fly ? { from: from == null ? "world" : from, to: to == null ? "world" : to } : to == null ? "world" : to;
}

// A one-line name for a scene in the timeline.
export function sceneLabel(s, i) {
  const first = (s.card && s.card.text) || s.subtitle || "";
  if (first) return first.length > 60 ? first.slice(0, 57) + "…" : first;
  const v = splitView(s.view);
  return v.toText ? `Show ${v.toText}` : `Scene ${i + 1}`;
}
