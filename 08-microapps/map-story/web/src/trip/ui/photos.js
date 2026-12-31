// Photos at a stop. Photos are shrunk on the device and kept with the trip in this browser. They are never uploaded.
import { newId } from "../model.js";
import { toast } from "../../ui/dom.js";
import { app } from "./ctx.js";

export async function addPhoto(file) {
  try {
    const bmp = await createImageBitmap(file, { imageOrientation: "from-image" }),
      k = Math.min(1, 1280 / Math.max(bmp.width, bmp.height)),
      c = document.createElement("canvas");
    c.width = Math.round(bmp.width * k);
    c.height = Math.round(bmp.height * k);
    c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
    bmp.close();
    const id = `p${newId()}`;
    app.photos.set(id, c);
    const blob = await new Promise((ok) => c.toBlob(ok, "image/jpeg", 0.86));
    await app.store.put({ id, photo: blob });
    return id;
  } catch {
    toast(
      /hei[cf]/i.test(`${file.type} ${file.name}`)
        ? "That is an iPhone HEIC photo, which this browser can't open. Save it as a JPG first, or pick a screenshot of it."
        : "This phone can't open that picture here. Try a JPG or a screenshot of it.",
    );
    return null;
  }
}
export async function loadPhotos(t) {
  for (const s of t.stops)
    if (s.photo && !app.photos.has(s.photo))
      try {
        const r = await app.store.get(s.photo);
        if (r && r.photo) app.photos.set(s.photo, await createImageBitmap(r.photo));
      } catch {
        /* the trip still plays without it */
      }
}
