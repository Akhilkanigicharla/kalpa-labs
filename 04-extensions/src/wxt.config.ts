import { defineConfig } from "wxt";

// v2.9 (24 Dec 2026): what Firefox (addons.mozilla.org) needs that Chrome does not. Sources, read 24 Dec 2026:
// MDN browser_specific_settings, extensionworkshop.com firefox-builtin-data-consent (mandatory for new add-ons since
// 3 Nov 2025), MDN externally_connectable (not in Firefox). Research: 04-extensions/research/firefox-amo-2026-12-24.md.
function firefoxOnly(m: Record<string, unknown>) {
  m.browser_specific_settings = { gecko: {
    id: "tab-lifeboat@kalpalabs.dpdns.org",   // permanent once on addons.mozilla.org: never change it
    strict_min_version: "140.0",              // 140 ESR: first release with built-in data consent and tab groups
    // Nothing is needed to use it; insights and feedback ask Firefox's own question first (lib/consent.ts).
    data_collection_permissions: { required: ["none"], optional: ["technicalAndInteraction", "personalCommunications", "personallyIdentifyingInfo", "financialAndPaymentInfo"] },
  } };
  delete m.externally_connectable;   // Firefox: the buyer pastes the key from the receipt (options page, Pro card)
  delete m.oauth2;                   // Google Drive backup is Chrome-only for now (needs a Firefox redirect address at Google)
  m.optional_permissions = (m.optional_permissions as string[] | undefined)?.filter((p) => p !== "identity");
}

// https://wxt.dev/api/config.html
export default defineConfig({
  // Firefox has no /_favicon/ (the pages fall back to a letter tile), so the permission is left out there.
  hooks: {
    "build:manifestGenerated": (wxt, manifest) => {
      // v2.1: Firefox has sidebar_action instead of Chrome's side panel, so both the permission and the key go there too
      if (wxt.config.browser === "firefox") { manifest.permissions = manifest.permissions?.filter((p) => p !== "favicon" && p !== "sidePanel"); delete (manifest as { side_panel?: unknown }).side_panel; firefoxOnly(manifest as Record<string, unknown>); }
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
    // v2.1 sidePanel: the popup can stay open beside the page (no install warning: developer.chrome.com/docs/extensions/reference/permissions-list, research 12 Dec 2026)
    permissions: ["tabs", "tabGroups", "alarms", "storage", "unlimitedStorage", "contextMenus", "favicon", "sidePanel"],
    side_panel: { default_path: "popup.html" },
    // keyboard shortcuts (a manifest key, not a permission). Alt+Shift+Y is free in both browsers (checked 28 Nov 2026:
    // support.google.com/chrome/answer/157179, support.microsoft.com/en-us/edge/microsoft-edge-keyboard-shortcuts and
    // learn.microsoft.com/en-us/deployedge/edge-learnmore-configurable-edge-commands; Chromium 1243 accepts it in e2e).
    // Users can change it at chrome://extensions/shortcuts.
    commands: {
      "save-all": { suggested_key: { default: "Alt+Shift+Y" }, description: "Save all tabs" },
      "save-window": { description: "Save this window" },
      "save-close-window": { description: "Save and close this window (Reopen brings it back)" },
    },
    // asked only when a Pro user turns on: the daily backup file (downloads) / Google Drive backup (identity)
    optional_permissions: ["downloads", "identity"],
    // Google Drive backup: public OAuth client id from the build setting (not a secret). Without it the Drive card says "being set up".
    ...(process.env.WXT_GOOGLE_CLIENT_ID ? { oauth2: { client_id: process.env.WXT_GOOGLE_CLIENT_ID, scopes: ["https://www.googleapis.com/auth/drive.appdata"] } } : {}),
    action: { default_title: "Tab Lifeboat" },
    // v2.4: after checkout, our own thank-you page hands the signed licence key to the extension (no install warning).
    externally_connectable: { matches: ["https://kalpalabs.dpdns.org/*"] },
    // A357: explicit CSP for our pages (research/v03-hardening-2026-11-27.md 1.1). Only our own scripts, no plugins,
    // images from the extension or data: (favicons we draw), network only to Google Drive + its token endpoint, and (v0.5) PostHog EU for opt-in insights and feedback the person sends.
    content_security_policy: {
      extension_pages: "default-src 'self'; script-src 'self'; object-src 'none'; img-src 'self' data:; connect-src https://www.googleapis.com https://oauth2.googleapis.com https://eu.i.posthog.com https://kalpalabs.dpdns.org; base-uri 'none'; form-action 'none'",
    },
  },
});
