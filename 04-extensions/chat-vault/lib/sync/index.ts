// The account-sync connectors. ChatGPT, Claude and Gemini are on at launch (lib/sync-policy.ts); DeepSeek and Grok are
// kept for a later beta and stay off by policy. Perplexity and Copilot have no connector at all: their terms ban
// third-party software outright (sync-terms-2026-12-23). Sources for each: research/sync-endpoints-2026-12-23.md.
import type { SiteId } from "../model";
import { chatgpt } from "./chatgpt";
import { claude } from "./claude";
import { deepseek } from "./deepseek";
import { gemini } from "./gemini";
import { grok } from "./grok";
import type { Connector } from "./types";

export const CONNECTORS: Partial<Record<SiteId, Connector>> = { chatgpt, claude, gemini, deepseek, grok };
export const connectorFor = (s: SiteId): Connector | undefined => CONNECTORS[s];
