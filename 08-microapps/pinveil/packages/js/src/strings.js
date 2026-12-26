// Every word the pad shows or speaks. None of them may contain a digit: counts are spelled out,
// and the Earphone Shift offset is spoken only (never written). Override any of them with `labels`.
const WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];
export const word = (n) => WORDS[n] || "several";

export const DEFAULT_LABELS = {
  title: "Enter your PIN",
  pad: "PIN keypad. The numbers are on the picture and move after every tap.",
  padBlank: "PIN keypad. Read the numbers on your phone.",
  clear: "Clear",
  clearName: "Clear and start again",
  back: "Back",
  backName: "Delete and start again",
  progress: (count, length) => word(count) + " of " + word(length) + " entered",
  checking: "Checking…",
  finished: "PIN sent. Please wait.",
  loading: "Loading the keypad…",
  reminder: "Still there? Tap your next number.",
  timedOut: "The keypad was cleared because nothing was tapped for a while.",
  expired: "This keypad has expired.",
  restart: "Start again",
  restarting: "Starting again…",
  failed: "Something went wrong. Your PIN was not sent.",
  offline: "No connection. Your PIN was not sent.",
  earphonesPrompt: "Put in your earphones. You will hear a number to add to each digit of your PIN. Nobody else should hear it.",
  earphonesConfirm: "My earphones are in",
  sayAgain: "Say it again",
  shiftHint: "Add the number you hear to your digit and tap the last figure of the sum.",
  // what is spoken (earphones only): {k} is the offset, never a PIN digit
  shiftSay: "add {k}",
  noSpeech: "This browser can't speak. Use another way to enter your PIN.",
  scan: "Scan this code with your phone's camera.",
  qrName: "Pairing code to scan with your phone",
  waitingPhone: "Waiting for your phone…",
  matchPrompt: "Does your phone show this same code?",
  sasName: (spoken) => "Match code: " + spoken,
  match: "They match",
  noMatch: "They don't match",
  rejected: "Pairing stopped because the codes didn't match. Nothing was sent.",
  veilHint: "Your phone shows where each number is. Tap the same spot here.",
  // WCAG 2.2 SC 3.3.8: remembering a PIN is a cognitive test, so the page should offer another way in (onAlternative)
  alternative: "Use another way to sign in",
  rows: ["Top row", "Second row", "Third row", "Bottom row"],
  cols: ["left", "middle", "right"],
};

export function mergeLabels(user) {
  const out = Object.assign({}, DEFAULT_LABELS, user || {});
  for (const [k, v] of Object.entries(out)) {
    if (typeof v === "string" && /[0-9]/.test(v) && k !== "shiftSay") throw new TypeError("PinVeil label '" + k + "' must not contain digits.");
  }
  return out;
}

export const spell = (digits) => String(digits).split("").map((d) => word(+d)).join(", ");
