// Ready stories on the start sheet. The three examples are the skill's fact-checked demos; "blank" is one world scene.
import { EXAMPLES } from "./examples.js";
import { clean } from "./schema.js";

export const TEMPLATES = [
  { id: "salt-march", name: "The Salt March, 1930", blurb: "Route, pins and a rolling number · reel 9:16" },
  { id: "telangana-te", name: "తెలంగాణ ఆవిర్భావం", blurb: "A state lights up, in Telugu · reel 9:16" },
  { id: "suez", name: "Why the Suez Canal matters", blurb: "Two sea routes, night look · YouTube 16:9" },
  { id: "blank", name: "Blank story", blurb: "One scene of the world to start from" },
];

export function fromTemplate(id) {
  if (id === "blank") return clean({ title: "My map story", scenes: [{ duration: 4, view: { from: "world", to: "India" }, subtitle: "" }] });
  const ex = EXAMPLES[id];
  if (!ex) throw new Error(`No template called ${id}`);
  return clean(JSON.parse(JSON.stringify(ex)));
}
