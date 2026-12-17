// Triple check, 12 Dec 2026: every reply the 2.0–2.2 screens can show, as a person sees it (numbers, dates and names
// filled in), must come out in all 6 languages. The real-browser walk (tests/e2e/i18n.e2e.mjs) found 11 English
// replies; this list covers every 2.x reply, including ones the walk can't reach (sync, verify, lock, archive).
import { describe, expect, it } from "vitest";
import { translate } from "../lib/i18n";

const SAMPLES = [
  // popup: tidy tools
  "Snoozed. It comes back 13/12 09:00. Find it in Backups & settings.", "Could not snooze this tab.", "Only web pages can be snoozed.",
  "Private tabs can't be snoozed.", "Pick when it should come back.", "You already have 500 snoozed tabs. Open or cancel some first.",
  "Grouped 7 tabs into 2 groups by site. Nothing was closed.", "Grouped 2 tabs into 1 group by site. Nothing was closed.",
  "No site has 2 or more loose tabs in this window.", "Could not group tabs.",
  "Rested 6 tabs. They stay in your tab strip and reload when you click them.", "Rested 1 tab. They stay in your tab strip and reload when you click them.",
  "No other tabs to rest right now.", "Could not rest tabs.", "This browser can't keep Tab Lifeboat on the side.",
  // popup: spaces
  "You're in Work 💼.", "Could not switch.", 'Switched to Study. What you had open (2 tabs) is saved in "Work 💼".', "Switched to Study.",
  'Saved this window as the space "Work 💼" (3 tabs). Switch between spaces with one click.', "Could not save the space.",
  "Give the space a name, for example Work or Study.", 'You already have a space called "work".', "You can have up to 12 spaces. Delete one first.",
  "Free includes 3 spaces. Pro gives you up to 12; your spaces stay as they are.", "Open the tabs for this space first, then save it.",
  "Spaces work in normal windows only.", "That space is gone.", "Switching. One moment.",
  // settings: tidy tabs, snoozed, restore mode
  "Comes back 13/12 09:00", "Tab rest is off.", "Saved. Idle tabs will rest by themselves; they reload when you click them.",
  "Archiving is off.", 'Saved. Old tabs will be saved as "Archived tabs", then closed.', "Archiving old tabs is part of Pro.",
  "Saved. Restores use this from now on.", "6 tabs resting now, out of 9 open tabs.", "Pick one of the choices.", "That snoozed tab is gone.",
  // settings: What changed?
  "No snapshot from that time yet. Tab Lifeboat takes one every 5 minutes while the browser is open.",
  "Compared with 12/12 16:27: 2 pages closed since then, 1 new page opened.",
  "Compared with 12/12 16:27: 1 page closed since then, 0 new pages opened.",
  "Nothing closed since 12/12 16:27. 0 new pages opened since.", "Reopen all 3", "Opened ✓", "Try again",
  "Reopened 2 pages in a new window.", "Those pages are already open.",
  // settings: Drive check, lock, sync
  "Check my backup", "Checking…", "Lock my backups", "Locking…", "New backups are no longer locked.", "No backups in your Google Drive yet.",
  "Off. Backups are private to your Google account but not locked.", "On. New backups are locked with your passphrase.",
  "Locked. A locked backup is in your Google Drive now. On a new computer, type this passphrase to restore.",
  "That passphrase doesn't open this backup. Check it and try again.", "That passphrase is too long. Keep it under 500 characters.",
  "This backup is locked. Type your backup passphrase to open it.", "This backup is locked. Type your backup passphrase, then press Open.",
  "This backup isn't locked.", "This backup was locked by a newer version of Tab Lifeboat. Update the extension first.",
  "This locked backup has unusual settings and can't be opened.", "The two passphrases are different. Type them again.",
  "Tick the box once you have written the passphrase down.", "Use at least 10 characters. A short sentence you will remember works well.",
  "Your newest backup is locked. Type its passphrase, then press Check my backup.",
  "Your newest backup (12/12 16:27) opens fine: 3 sessions, 20 tabs.", "Backup checked 12/12 16:27: it opens and matches your tabs.",
  "The last check 12/12 16:27 found a backup that didn't open. Press Back up now to make a fresh one.",
  "Sync is off. Saved sessions stay on this computer.", "Sync is on. It checks your other computers' backups every hour.",
  "Sync is on. Install Tab Lifeboat on your other computer and connect the same Google account there.", "Sync is part of Pro.", "Syncing…",
  "Synced with 1 other computer: 2 sessions added.", "Synced with 2 other computers: 0 sessions added.", "Last synced 12/12 16:27.",
  "Last synced 12/12 16:27. Locked backups from 1 computer: open one of each below once with its passphrase, and sync takes them from then on.",
  "Google sign-in didn't finish. Press Connect again.", "Google sign-in needed. Press Connect Google Drive again.",
  "Google sign-in was cancelled. Press Connect again when you're ready.", "Unknown computer · 3 sessions · 20 tabs · 12 KB · locked 🔒",
  "Save 17%", "After 15 minutes", "After 1 hour", "After 2 hours",
  // v2.3 notes and tags, welcome page (17 Dec 2026)
  "Edit note", "Add note", "Note and tags: Work 💼", "What is this session for?", "Tags (up to 8, separated by commas)", "e.g. work, research",
  "487 characters left", "Save note", "Could not save the note. Your text is still here.", "Note saved.", "Note and tags removed.",
  "Search names, notes, #tags", "Search saved sessions by name, note or tag", "Show only sessions with this tag",
  "Your tabs are safe now", "Tab Lifeboat is on · no account, nothing to set up", "Already working",
  "Tab Lifeboat saves every open window, tab and tab group every 5 minutes, on this computer only. If the browser crashes or closes, open Tab Lifeboat and press Restore.",
  "First copy saved just now.", "The first copy is saved within 5 minutes.", "Three things worth a minute", "Pin the button.",
  "Click the puzzle piece next to the address bar, then the pin beside Tab Lifeboat.", "to save all tabs from anywhere.", "Bring your old tabs.",
  "Import from OneTab, Session Buddy, Toby, Arc, a bookmarks file or a list of links. Nothing is lost if the import fails.", "Import tabs",
  "Keep a copy outside the browser.", "Download a backup file now and then, or back up to your own Google Drive with Pro.", "14 days of Pro, free",
  "Every feature is open for 14 days: Google Drive backup, sync between your computers, up to 12 spaces, auto-archive and the full snapshot history. No card needed. After that, saving and restoring stay free forever.",
  "Private by design: your tabs never leave this computer unless you turn on Google Drive backup, and then they go only to your own Drive.",
];
const NAMES = ["Work 💼", "Study", "work", "Archived tabs"];

const KEEP = [...NAMES, "Tab Lifeboat", "Google Drive", "Google", "Pro", "Free", "KB", "OneTab", "Session Buddy", "Toby", "Arc"];
const strip = (x: string) => { let r = x; for (const k of KEEP) r = r.split(k).join(" "); return r.toLowerCase(); };
/** Three English words in a row from the original still in the output means a sentence was left in English. */
function leftEnglish(src: string, out: string): boolean {
  if (out === src) return true;
  const w = strip(src).match(/[a-z']+/g) ?? []; const o = ` ${(strip(out).match(/[a-z']+/g) ?? []).join(" ")} `;
  for (let i = 0; i + 2 < w.length; i++) if (o.includes(` ${w[i]} ${w[i + 1]} ${w[i + 2]} `)) return true;
  return false;
}

describe("2.x replies in every language", () => {
  for (const l of ["ro", "es", "de", "fr", "pt", "hi"]) it(l, () => {
    expect(SAMPLES.filter((s) => leftEnglish(s, translate(s, l)))).toEqual([]);
  });
});
