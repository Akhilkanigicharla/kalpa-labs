// Pro in the story studio: the shared sheet, plus this page's state and redraw.
import { onPro } from "./pro-sheet.js";
import { app } from "./ctx.js";
import { draw } from "./preview.js";

onPro((state) => { app.pro = state; draw(); });
export { bindPro, openPro, refreshPro } from "./pro-sheet.js";
