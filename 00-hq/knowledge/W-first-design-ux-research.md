# W-first-design-ux-research · UX researcher (Design): What a buyer still doubts before paying ₹299

_Agent: Kavi · model gemini-3.5-flash-lite · Vigil: PASS (openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-26T08:24:04Z · status: waits for the free editor (closer.py)_

Buyers hesitate. They want certainty before the ₹299 leaves their wallet. The friction points rank high.

**Top Friction Points**
1️⃣ Claude plan requirement
2️⃣ Lack of paid-user proof
3️⃣ International payment limits

**Doubt Analysis**

| Doubt | Page Answer (Quote) | Status |
| :--- | :--- | :--- |
| Do I need a paid Claude plan? | "The two skills need a paid Claude plan with code execution turned on" – `00-hq/site/map-story/index.html#L100-L102` (UNVERIFIED) | Answered |
| Will you collect my personal data? | "No. Your payment company sends the receipt." – `00-hq/site/map-story/index.html#L120-L122` | Answered |
| Does it support my language? | "...in English, Telugu or Hindi." – `00-hq/site/map-story/index.html#L20-L25` | Answered |
| Is this an official Anthropic tool? | "Kalpa Labs is not linked to or endorsed by Anthropic." – `00-hq/site/map-story/index.html#L130-L131` | Answered |
| Can I get a refund? | "full refund if asked within 7 days of paying and it doesn't work as described" – `00-hq/agents/company-facts.md#L55-L57` | Answered |
| Can I pay from outside India? | "opens soon" – `00-hq/agents/company-facts.md#L20-L22` | Answered |
| How do I find my order link? | "Your order page link is your way back" – `00-hq/site/map-story/index.html#L120-L122` | Answered |
| Have others used this? | MISSING | UNVERIFIED (Need customer testimonials) |

**Design Critique**
* FAQ Accordions: Lacking distinct expanded/collapsed visual states – `00-hq/site/map-story/index.html#L110-L125` (details element styling).
* Footer Navigation: Low contrast for "muted" text on dark backgrounds – `00-hq/site/map-story/index.html#L132-L134` (footer span classes).
* Interactive Elements: Missing tap feedback for mobile users – `/tap.css` included at `00-hq/site/map-story/index.html#L14` but unapplied on custom wrappers.

Source: [00-hq/site/map-story/index.html](https://kalpalabs.dpdns.org/map-story/)
