// How the thank-you page (/kits/thanks/) waits for the webhook. Cloudflare KV can serve a cached "not found" for about
// 60 s after the first read, so keep asking for at least 3 minutes: every 3 s for the first 30 s, then every 10 s.
export const POLL_DELAYS_MS: number[] = [...Array(10).fill(3000), ...Array(15).fill(10000)];
