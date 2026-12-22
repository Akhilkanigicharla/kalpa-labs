// Share links for the 2.7 share page tests and screenshots, made the way the extension makes them (SHARE-SPEC-2.7.md):
// v1. + base64url(deflate-raw(UTF-8 JSON)). Run directly to print a sample link: node 00-hq/site/tests/tlb_share_fixture.mjs
import { deflateRawSync } from "node:zlib";
export const payload = (obj) => deflateRawSync(Buffer.from(typeof obj === "string" ? obj : JSON.stringify(obj), "utf8")).toString("base64url");
export const link = (obj) => `v1.${payload(obj)}`;
// 3 groups (2 coloured + loose tabs), 8 tabs, one javascript: link that must be dropped.
export const SAMPLE = {
  n: "Goa trip plan 🏖️",
  g: [
    ["Flights & stays", "blue", [["https://www.makemytrip.com/flights/", "Cheap flights Hyderabad to Goa"], ["https://www.booking.com/city/in/goa.html", "Hotels in Goa"], ["https://www.irctc.co.in/nget/train-search", ""]]],
    ["Things to do", "orange", [["https://en.wikipedia.org/wiki/Goa", "Goa - Wikipedia"], ["https://www.youtube.com/watch?v=dQw4w9WgXcQ", "Top 10 beaches in North Goa | travel vlog with a very long title that keeps going and going"], ["javascript:alert(1)", "Click me"]]],
    ["", "", [["https://maps.google.com/?q=Baga+Beach", "Baga Beach - Google Maps"], ["http://example.com/menu?item=fish", "Fish thali menu"]]],
  ],
  r: "K7M2QP9X",
};
if (import.meta.url === `file://${process.argv[1]}`) console.log(link(SAMPLE));
