# A298 · SignuDoc for Kalpa client agreements (3 Dec 2026)

**Verdict:** good code, MIT, easy to run, **but its "$0 on Vercel" route is not allowed for us**: Vercel's free Hobby plan is for personal, non-commercial use only, and Kalpa client agreements are business use. So: no deploy until Akhil picks a host (CEO line C105). Nothing was deployed, no account was made.

Repo: github.com/NYLLON-SOFTWARE/SignuDoc (made by Kevin Rose's company Nyllon Software; package.json version 0.9.6, 632 commits on main, read 3 Dec 2026 through the public GitHub pages; a clone was not possible from this cloud run, so no tests of theirs were run here).

## 1. Licence (rule 3)

| Part | Licence | OK for a sold product? |
|---|---|---|
| SignuDoc code | MIT, "Copyright (c) 2026 Nyllon Software" (LICENSE file, read today) | Yes, keep the notice |
| Bundled fonts (Great Vibes, Noto Sans, Noto Sans CJK, Liberation Sans) | SIL OFL 1.1 (THIRD_PARTY_NOTICES.md) | Yes, ship the licence texts |
| PDF.js worker + fonts | Apache-2.0; Foxit fonts under PDFium terms | Yes |
| npm dependencies (19 runtime, checked with `npm view <pkg> license` today) | MIT or Apache-2.0, except `node-forge` = "BSD-3-Clause OR GPL-2.0" (we take BSD-3) and `botid` = "SEE LICENSE IN LICENSE.md" (Vercel's own terms) | Yes; keep BotID **off** (it is off unless `BOTID=1`) |

No GPL/AGPL code is required. We copy nothing into our repo; we would run their code as is.

## 2. What it stores (DPDP)

- Postgres: accounts, envelopes, signer names + emails, signer **IP address and browser** (on the audit certificate), hash-chained audit trail, consent record.
- File store: the PDFs (private, no public URLs), sealed copies, audit certificates.
- Email (Resend): invitations, reminders, finished copies. Resend keeps email data 30 days on every plan (resend.com/pricing, today).
- Kalpa would be the **data fiduciary** for its own client agreements: needs our privacy notice link in the app, a support address someone reads, a retention period (Settings), and answers to data requests. Same lawyer read as C74 / C23.

## 3. Free-tier facts (rule 8: provider page fetched today + a second source)

| Service | Free limit that matters | Source today | Second source |
|---|---|---|---|
| Vercel Hobby (hosting) | **Personal or non-commercial use only** (Terms of Service §4) | vercel.com/legal/terms §4 (search excerpt today) | sofast.host + thesearchsherpa.com (both Nov 2026), and SignuDoc's own README says the same |
| Vercel Blob (files) | 1 GB stored, 10,000 simple + 2,000 advanced operations a month; over the limit Blob is **blocked for 30 days**, no overage | vercel.com/docs/vercel-blob/usage-and-pricing (updated 23 Sep 2026) | SignuDoc README cost table (same numbers) |
| Neon (Postgres) | 1 GB storage + 100 CU-hours per project a month, no card | neon.com/pricing | SignuDoc README (links neon.com free-plan FAQ) |
| Resend (email) | 3,000 emails a month, **100 a day**, 3 domains | resend.com/pricing | SignuDoc README |
| Vercel Pro | $20 a month | **unverified** (README + one blog; Vercel's pricing page not fetched) | – |

README estimate: about 250 two-signer documents a month fit the free limits (Blob uploads are the bottleneck). Kalpa needs far fewer.

## 4. Deploy steps (when Akhil has picked a host and said "go")

Route A, as the README describes (only on a **paid** Vercel Pro plan for business use, Akhil's money decision):
1. Akhil: "Deploy to Vercel" button from the repo → copies it to his GitHub → add Resend + Neon + private Blob from the Vercel screen (free plans) → Deploy. Tables are made by the build.
2. **Before** step 1 finishes, add the env vars in §5 (rows 1–4), so the first visitor cannot take the admin account.
3. Open the site with the `SETUP_TOKEN`, name the organisation "Kalpa Labs", set the support email, make the admin account (Akhil, with two-step sign-in on).
4. Settings → Organisation: send-from address on our own domain (add the DNS records it lists).
5. Settings: retention period, link to `kalpalabs.dpdns.org/privacy`, require email one-time code for every signer.
6. Claude test: send one dummy PDF to Akhil's own email, sign on a 390 px phone, drop the sealed copy on /verify. Then the client agreement and the glow-up form (C74) as templates.

Route B (unverified, needs checking before advising): the Docker build off Vercel (`docker-compose.yml`, `STORAGE_DRIVER=local`, `CLIENT_IP_HEADER`) on a host whose free plan allows business use **and** keeps files on a disk that survives restarts, with Neon for Postgres. Free Hugging Face Spaces lose their disk on restart, so they do not fit as is.

## 5. Security review (from README, `.env.example`, SECURITY.md listing, package.json; code not executed)

Good already: private file store, strict CSP, rate limits kept in Postgres, signing links hashed at rest, sign-in lockout after 10 wrong passwords, optional TOTP + SSO, hash-chained audit trail, PAdES seal on every finished PDF, /verify checks a file without uploading it, daily backups (off by default), unit + DB + browser tests on every PR upstream.

| # | Risk | Fix we apply |
|---|---|---|
| 1 | First visitor to `/setup` becomes admin | Set `SETUP_TOKEN` before the first deploy |
| 2 | Login secret is derived from the DB password by default | `STRICT_SECRETS=1` + our own `BETTER_AUTH_SECRET` (32+ random chars), set by Akhil in Vercel secrets, never in chat |
| 3 | `/api/internal/*` cleanup routes open by default | `CRON_SECRET` (strict mode refuses calls without it) |
| 4 | Seal uses a self-signed certificate: PDF readers show "unknown signer" | Accept for simple agreements, or later a CA `.p12`; add `SEAL_TIMESTAMP_URL` for a trusted time |
| 5 | `npm audit --omit=dev` on our own lockfile of their package.json (3 Dec): 4 high via `@vercel/blob` → `@vercel/oidc` → `zod` (GHSA-mrhx-c7xc-m3w5, memory use on oversized input) + 1 low `node-forge` 1.4.3 (GHSA-w73w-hhm4-q25p, fixed in 1.4.4). Their own lockfile and `overrides` may differ | Pin the latest release, re-run `npm audit` on their lockfile before deploy; no high left without a fix |
| 6 | Free Blob store stops for 30 days when over the limit: signing breaks | Keep backups off on Hobby-size stores; usage alert at 70% |
| 7 | Resend free plan: 100 emails a day | Fine for Kalpa volume; batch reminders |
| 8 | Upstream update workflow opens PRs into our copy (supply chain) | Read each release diff before merging; never auto-merge |
| 9 | Young project (2026, many AI-co-authored commits) | Pin a tagged release; run their test suite once in Codespaces before use |
| 10 | Signing pages are English only | OK for agreements; the glow-up form's Telugu text goes inside the PDF itself |
| 11 | Data region defaults to US | Choose Mumbai (`bom1`) for Blob; Neon region **unverified** for India |

## 6. Legal note (not advice; a lawyer reads it, C23/C74)

SignuDoc makes simple electronic signatures (typed or drawn + email link + optional code). Its README says it is not for documents that need advanced/qualified signatures, wills, court or property papers. Whether a simple e-signature is enough for each Kalpa document under Indian law (IT Act 2000 e-contracts and its e-signature rules) is for the lawyer to say; until then use it only for ordinary service agreements and permission forms.

Sources (fetched 3 Dec 2026): github.com/NYLLON-SOFTWARE/SignuDoc (README, LICENSE, THIRD_PARTY_NOTICES.md, .env.example, package.json); vercel.com/legal/terms; vercel.com/docs/limits/fair-use-guidelines; vercel.com/docs/vercel-blob/usage-and-pricing; neon.com/pricing; resend.com/pricing; sofast.host/blog/is-vercel-free; thesearchsherpa.com/is-vercel-free-for-small-business; npm registry (`npm view`, `npm audit`).
