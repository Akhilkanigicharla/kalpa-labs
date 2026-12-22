// The product's name in one place. Akhil picked SearchMyAIChats on 22 Dec 2026 (it adds up to 6 in Chaldean and
// says what it does). Every screen, the manifest, exports and the page button read it from here.
export const BRAND = {
  name: "SearchMyAIChats",
  /** Used in file names and the page button. */
  short: "SearchMyAIChats",
  /** Backup files carry this kind; keep it stable across renames so old backups still restore. */
  backupKind: "ai-chat-vault-backup",
} as const;
