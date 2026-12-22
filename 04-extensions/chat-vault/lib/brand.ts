// The product's name in one place. The final name is still Akhil's pick (22 Dec 2026), so every screen, the manifest,
// exports and the page button read it from here: changing it is a one-line edit plus the product page.
export const BRAND = {
  name: "AI Chat Vault",
  /** Used in file names and the page button. */
  short: "Chat Vault",
  /** Backup files carry this kind; keep it stable across renames so old backups still restore. */
  backupKind: "ai-chat-vault-backup",
} as const;
