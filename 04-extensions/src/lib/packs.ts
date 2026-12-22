// v2.7 starter packs: ready-made tab groups added in one tap (research/v27-unique-features-2026-12-19.md, item 5).
// Shipped inside the extension (no remote lists, no remote code). Only well-known, official or long-lived home pages;
// checked by hand on 19 Dec 2026. A pack is saved as a session (with its group name and colour), so it can be opened,
// edited and shared like anything the person saved.
import type { GroupColor } from "./model";

export interface Pack { id: string; title: string; about: string; color: GroupColor; tabs: [url: string, title: string][] }
export const PACKS: Pack[] = [
  { id: "exam-india", title: "Exam prep (India)", about: "Official exam sites and free NCERT books", color: "orange", tabs: [
    ["https://upsc.gov.in/", "UPSC"], ["https://ssc.gov.in/", "Staff Selection Commission"], ["https://ncert.nic.in/textbook.php", "NCERT textbooks"],
    ["https://www.khanacademy.org/", "Khan Academy"], ["https://en.wikipedia.org/wiki/Main_Page", "Wikipedia"]] },
  { id: "job-hunt", title: "Job hunt", about: "Job boards and a place to write your CV", color: "blue", tabs: [
    ["https://www.linkedin.com/jobs/", "LinkedIn Jobs"], ["https://www.naukri.com/", "Naukri"], ["https://www.indeed.com/", "Indeed"],
    ["https://wellfound.com/jobs", "Wellfound (startup jobs)"], ["https://docs.google.com/document/", "Google Docs"]] },
  { id: "learn-code", title: "Learn to code", about: "Free, well-known courses", color: "green", tabs: [
    ["https://developer.mozilla.org/en-US/docs/Learn_web_development", "MDN: Learn web development"], ["https://www.freecodecamp.org/learn", "freeCodeCamp"],
    ["https://cs50.harvard.edu/x/", "Harvard CS50x"], ["https://roadmap.sh/", "roadmap.sh"], ["https://github.com/", "GitHub"]] },
  { id: "news", title: "Morning news", about: "World and India news", color: "red", tabs: [
    ["https://www.bbc.com/news", "BBC News"], ["https://www.reuters.com/", "Reuters"], ["https://apnews.com/", "AP News"], ["https://www.thehindu.com/", "The Hindu"]] },
  { id: "study", title: "Research and study", about: "Look things up, read papers, translate", color: "purple", tabs: [
    ["https://scholar.google.com/", "Google Scholar"], ["https://en.wikipedia.org/wiki/Main_Page", "Wikipedia"], ["https://translate.google.com/", "Google Translate"], ["https://www.coursera.org/", "Coursera"]] },
  { id: "trip", title: "Plan a trip", about: "Maps, trains, flights and stays", color: "cyan", tabs: [
    ["https://www.google.com/maps", "Google Maps"], ["https://www.irctc.co.in/", "IRCTC trains"], ["https://www.skyscanner.net/", "Skyscanner flights"], ["https://www.booking.com/", "Booking.com stays"]] },
];
