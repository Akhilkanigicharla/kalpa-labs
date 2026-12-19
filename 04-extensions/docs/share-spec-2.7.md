# Tab Lifeboat 2.7 share + invite spec (shared by the extension and the site; 19 Dec 2026)

## Share link
https://kalpalabs.dpdns.org/tab-lifeboat/s/#v1.<payload>
payload = base64url (no padding) of deflate-raw (CompressionStream("deflate-raw")) of UTF-8 JSON:
{"n": "<share name, <=100 chars>", "g": [["<group title <=100>", "<color or ''>", [["<url>", "<tab title <=120>"], ...]], ...], "r": "<optional sharer invite code>"}
- color one of grey blue red yellow green pink purple cyan orange, or "" for tabs not in a group.
- url: http/https only, <= 2048 chars. Anything else is dropped on decode.
- limits on decode: payload string <= 60,000 chars, inflated JSON <= 200,000 bytes, <= 100 tabs total, <= 20 groups.
- titles may be "" (dropped to keep links short); show the host instead.
- "r": optional invite code /^[A-HJ-NP-Z2-9]{8}$/.

## Invite code
code = first 8 chars of a base32 encoding (alphabet ABCDEFGHJKLMNPQRSTUVWXYZ23456789) of SHA-256(secret), where secret
is a 32-byte random base64url string kept only in the extension (storage.local "refSecret"). Encoding: take the digest
bytes as a bit stream, 5 bits per char, most significant bit first.
Invite page: https://kalpalabs.dpdns.org/tab-lifeboat/invite/#<CODE>

## Page <-> extension messages (externally_connectable, origin https://kalpalabs.dpdns.org, path under /tab-lifeboat/)
Extension id kkdmhgljkdoclnifiegbiaklgjmnbfcc. chrome.runtime.sendMessage(EXT_ID, msg, reply)
- {type:"ping"} -> {ok:true, app:"tab-lifeboat", v:"2.7.0"}
- {type:"share-open", link:"v1.<payload>"} -> {ok:true}; extension opens its own preview page; the user confirms there. Nothing opens without that tap.
- {type:"invite", code:"ABCDEFGH"} -> {ok:true, days:7} or {ok:false, error:"used"|"own"|"bad"}
- existing {type:"licence-set", key} unchanged.

## Referral reward (server, 00-hq/site/netlify/functions)
- /tlb/buy?bill=..&cur=..&ref=CODE -> checkout metadata.ref = CODE (only if valid)
- webhook: first paid licence (lifetime payment.succeeded, or first subscription.active) with metadata.ref -> store ref:<CODE> credit {lic, at}
- POST /tlb/api/ref {secret} (extension pages only, CORS like refresh) -> server computes CODE from secret;
  credits older than 14 days whose licence is not revoked are claimed: +30 days each (cap 12 claimed per 365 days);
  answer {state:"ready", key, exp, added, pending} | {state:"none", pending} | {state:"bad"} | {state:"not-set-up"}
- reward key: licence id "ref-<CODE>", kind "month", exp = max(now, previous exp) + 30 days x added.
- Friend side: invite code gives 7 extra trial days once per install (local), and is sent as ref at checkout.
- Never reward installs, ratings or reviews (Chrome Web Store policy bans incentivized installs/reviews).
