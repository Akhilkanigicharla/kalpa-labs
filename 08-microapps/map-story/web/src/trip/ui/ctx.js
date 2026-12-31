// Shared state of the trip maker page.
import { createHistory } from "../../state/history.js";
import { blank, clean } from "../model.js";
export const app = {
  id: null,
  pro: { pro: false, why: "none" },
  legs: [],
  scene: null,
  plan: null,
  t: 0,
  playing: false,
  exporting: null,
  photos: new Map(),
  assets: null,
  listeners: new Set(),
  locked: false,
};
export const history = createHistory(blank(), {
  onChange: (t, why) => {
    for (const f of app.listeners) f(t, why);
  },
});
export const trip = () => history.get();
export const edit = (fn, key) =>
  app.locked
    ? trip()
    : history.apply((t) => {
        const n = fn(t);
        return n === t ? t : clean(n);
      }, key);
