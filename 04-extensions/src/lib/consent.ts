// v2.9 (24 Dec 2026): Firefox's own data-consent switches (Akhil: Edge did not let him in, Firefox wanted).
// Firefox 140+ asks the person at install and at run time before an add-on sends data anywhere, using the categories in
// the manifest's browser_specific_settings.gecko.data_collection_permissions (extensionworkshop.com/documentation/
// develop/firefox-builtin-data-consent, read 24 Dec 2026). Tab Lifeboat declares required "none" and asks only when the
// person turns a sending feature on: usage insights, or pressing Send on the feedback page.
// Chrome has no such switch, so on Chrome every helper here answers "yes" and the existing opt-in rules stay as they are.

/** Firefox data categories this add-on can ask for (all optional, none needed to use it). */
export const CONSENT = {
  insights: ["technicalAndInteraction"],
  feedback: ["technicalAndInteraction", "personalCommunications"],
  feedbackEmail: ["technicalAndInteraction", "personalCommunications", "personallyIdentifyingInfo"],
  pay: ["financialAndPaymentInfo"],   // v2.9: the payment ID goes to our server to turn Pro on, then a daily check
} as const;
export type ConsentKind = keyof typeof CONSENT;

type DataPerms = { data_collection?: string[] };
type PermApi = { request(p: DataPerms): Promise<boolean>; contains(p: DataPerms): Promise<boolean> };

export const isFirefox = (): boolean => import.meta.env.BROWSER === "firefox";

/** Inside a click or change handler: Firefox shows its own question; true when the person allowed it. */
export async function askConsent(kind: ConsentKind, api?: PermApi, firefox = isFirefox()): Promise<boolean> {
  if (!firefox) return true;
  try { return await (api ?? (browser.permissions as unknown as PermApi)).request({ data_collection: [...CONSENT[kind]] }); }
  catch { return false; }
}
/** Before anything is sent: true on Chrome, and on Firefox only while the person's yes still stands. */
export async function hasConsent(kind: ConsentKind, api?: PermApi, firefox = isFirefox()): Promise<boolean> {
  if (!firefox) return true;
  try { return await (api ?? (browser.permissions as unknown as PermApi)).contains({ data_collection: [...CONSENT[kind]] }); }
  catch { return false; }
}
