// How each AI site lets its users download their own chats, step by step, as checked on 23 Dec 2026. Each guide names
// where its facts come from; where only third-party guides describe a menu, the guide says so in its `honest` line.
// `open` is always the site's own settings page (or its home page when the settings have no address of their own).
import type { SiteId } from "./model";

export interface Guide {
  site: SiteId;
  /** Numbered steps, in the words the site's own screens use. */
  steps: string[];
  /** The site's own page where the export starts. */
  open: string;
  /** Everything arrives at once (Copilot) or by email later. */
  instant: boolean;
  /** How long the site says it may take, and how long its download link works. */
  wait: string; expiry: string;
  /** Days the emailed link works, for the reminder (0 = no link). */
  linkDays: number;
  /** What a chat in the vault links back to. */
  links: string;
  /** Anything a buyer should know up front, said plainly. */
  honest?: string;
  sources: string[];
}

export const GUIDES: Guide[] = [
  {
    site: "chatgpt",
    steps: ["Sign in at chatgpt.com in a browser.", "Open your profile menu › Settings › Data controls.", "Next to Export data, press Export, then Confirm export.",
      "Wait for ChatGPT's email (or text). It can take up to 7 days.", "Open the link while signed in to the same account and download the zip.", "Drop the whole zip in the box at the top. No need to unzip it."],
    open: "https://chatgpt.com/#settings/DataControls", instant: false, wait: "up to 7 days", expiry: "24 hours after the email arrives", linkDays: 1,
    links: "Each chat opens on chatgpt.com, exactly where you left it.",
    honest: "Business and Enterprise workspaces can't export; ask the workspace owner. Big exports come as several conversations-000.json files: drop the zip and they're all read.",
    sources: ["https://help.openai.com/en/articles/7260999"],
  },
  {
    site: "claude",
    steps: ["Open claude.ai in a browser, or the Claude desktop app (the phone apps can't export).", "Go to Settings › Privacy.", "Press Export data.",
      "Watch your email for the download link.", "Sign in to Claude, then download the file.", "Drop the zip in the box at the top."],
    open: "https://claude.ai/settings/data-privacy-controls", instant: false, wait: "usually a short while", expiry: "24 hours after the email arrives", linkDays: 1,
    links: "Each chat opens on claude.ai, exactly where you left it.",
    honest: "If the link has expired, press Export data again for a fresh one.",
    sources: ["https://support.claude.com/en/articles/9450526"],
  },
  {
    site: "gemini",
    steps: ["Open Google Takeout, signed in to the Google account you use for Gemini.", "Press Deselect all.",
      "Tick My Activity, press All activity data included, press Deselect all, tick only Gemini Apps, then OK.",
      "Optional: under Multiple formats, pick JSON for activity records. HTML works too.", "Press Next step: Send download link via email, Export once, .zip, then Create export.",
      "Download every zip in Google's email and drop them all in the box at the top."],
    open: "https://takeout.google.com/", instant: false, wait: "a few hours to a few days (most arrive the same day)", expiry: "7 days after the email arrives", linkDays: 7,
    links: "Chats open on gemini.google.com where Google's file gives the chat's link; otherwise Gemini's home page.",
    honest: "Google may send two zips: the big one holds your chats and pictures; the small one with only archive_browser.html is Google's index page. Pictures are noted on each message, not copied.",
    sources: ["https://support.google.com/gemini/answer/16920332"],
  },
  {
    site: "deepseek",
    steps: ["Open chat.deepseek.com in a browser and sign in.", "Bottom left: open your profile › Settings › Data.", "Next to Export data, press Export.",
      "When the button turns into Download, press it.", "Drop the zip (deepseek_data-….zip) in the box at the top."],
    open: "https://chat.deepseek.com/", instant: true, wait: "a few minutes", expiry: "about 7 days", linkDays: 7,
    links: "Each chat opens on chat.deepseek.com, exactly where you left it.",
    honest: "DeepSeek's privacy policy says you can copy your chat history from your settings; the menu names here come from 2026 guides, as DeepSeek has no help page for it. Don't see it? Use Save on each chat.",
    sources: ["https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html", "https://joindeleteme.com/ai-privacy-settings/deepseek-privacy-settings-guide/"],
  },
  {
    site: "grok",
    steps: ["Open grok.com and sign in.", "Open Settings › Data Controls.", "Choose to download your account data and confirm.",
      "xAI prepares a zip and sends a download link.", "Drop the zip in the box at the top (we read prod-grok-backend.json inside)."],
    open: "https://grok.com/", instant: false, wait: "not stated by xAI", expiry: "not stated by xAI", linkDays: 0,
    links: "Each chat opens on grok.com, exactly where you left it.",
    honest: "xAI's FAQ points to Settings › Data Controls; how the file arrives comes from 2026 guides. If you can't find it, xAI's privacy portal takes requests.",
    sources: ["https://x.ai/legal/faq"],
  },
  {
    site: "perplexity",
    steps: ["Sign in on perplexity.ai in a browser.", "Open Account details.", "Press Export my data.", "Perplexity emails you a download link.", "Drop the file in the box at the top."],
    open: "https://www.perplexity.ai/account/details", instant: false, wait: "not stated by Perplexity", expiry: "not stated by Perplexity", linkDays: 0,
    links: "Threads open on perplexity.ai.",
    honest: "Perplexity doesn't say what its export holds. If no threads are found in it, use the browser-history list below and Save on each thread.",
    sources: ["https://www.perplexity.ai/hub/legal/self-serve-data-options"],
  },
  {
    site: "copilot",
    steps: ["Go to account.microsoft.com/privacy and sign in.", "Open Copilot › Your Copilot app activity history › Copilot apps.",
      "Press Export all activity history. A CSV file downloads straight away.", "Drop the CSV in the box at the top."],
    open: "https://account.microsoft.com/privacy", instant: true, wait: "straight away", expiry: "no link: the file downloads", linkDays: 0,
    links: "Opens Copilot's home page: this export has no chat links.",
    sources: ["https://support.microsoft.com/en-us/privacy/manage-your-copilot-activity-history-in-the-privacy-dashboard"],
  },
];

export const guideFor = (s: SiteId) => GUIDES.find((g) => g.site === s)!;
