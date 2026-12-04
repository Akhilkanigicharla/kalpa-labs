import { defineConfig } from "wxt";

// https://wxt.dev/api/config.html
export default defineConfig({
  // Firefox has no /_favicon/ (the pages fall back to a letter tile), so the permission is left out there.
  hooks: {
    "build:manifestGenerated": (wxt, manifest) => {
      if (wxt.config.browser === "firefox") manifest.permissions = manifest.permissions?.filter((p) => p !== "favicon");
    },
  },
  manifest: {
    // v0.6: the store listing shows in the visitor's language (public/_locales: en, ro, es, pt_BR, de, fr, hi)
    name: "__MSG_extName__",
    description: "__MSG_extDesc__",
    default_locale: "en",
    // contextMenus: no install warning (developer.chrome.com/docs/extensions/reference/permissions-list, read 28 Nov 2026)
    // favicon (v0.4): site icons from Chrome's own cache via /_favicon/. No install warning when paired with "tabs"
    // (developer.chrome.com/docs/extensions/how-to/ui/favicons, read 4 Dec 2026), so the update is not paused for users.
    permissions: ["tabs", "tabGroups", "alarms", "storage", "unlimitedStorage", "contextMenus", "favicon"],
    // keyboard shortcuts (a manifest key, not a permission). Alt+Shift+Y is free in both browsers (checked 28 Nov 2026:
    // support.google.com/chrome/answer/157179, support.microsoft.com/en-us/edge/microsoft-edge-keyboard-shortcuts and
    // learn.microsoft.com/en-us/deployedge/edge-learnmore-configurable-edge-commands; Chromium 1243 accepts it in e2e).
    // Users can change it at chrome://extensions/shortcuts.
    commands: {
      "save-all": { suggested_key: { default: "Alt+Shift+Y" }, description: "Save all tabs" },
      "save-window": { description: "Save this window" },
    },
    // asked only when a Pro user turns on: the daily backup file (downloads) / Google Drive backup (identity)
    optional_permissions: ["downloads", "identity"],
    // Google Drive backup: public OAuth client id from the build setting (not a secret). Without it the Drive card says "being set up".
    ...(process.env.WXT_GOOGLE_CLIENT_ID ? { oauth2: { client_id: process.env.WXT_GOOGLE_CLIENT_ID, scopes: ["https://www.googleapis.com/auth/drive.appdata"] } } : {}),
    action: { default_title: "Tab Lifeboat" },
    // A357: explicit CSP for our pages (research/v03-hardening-2026-11-27.md 1.1). Only our own scripts, no plugins,
    // images from the extension or data: (favicons we draw), network only to Google Drive + its token endpoint, and (v0.5) PostHog EU for opt-in insights and feedback the person sends.
    content_security_policy: {
      extension_pages: "default-src 'self'; script-src 'self'; object-src 'none'; img-src 'self' data:; connect-src https://www.googleapis.com https://oauth2.googleapis.com https://eu.i.posthog.com; base-uri 'none'; form-action 'none'",
    },
  },
});
