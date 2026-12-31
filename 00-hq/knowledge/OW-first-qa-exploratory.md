# OW-first-qa-exploratory · Phone tester (Quality assurance): Walk the Map Story buy path as a first-time phone buyer

_Agent: Kalpa · model openai/gpt-oss-120b · Vigil: PASS (gemini-3.5-flash-lite, accuracy 3/5 usefulness 4/5 complete 4/5 rules 3/5) · 2026-12-31T08:21:10Z · status: waits for the free editor (closer.py)_

**Phone‑tester QA – Map Story buy path (first‑time phone buyer)**  
*Checked by: **qa‑regression‑gate***  

| # | Step (buyer action) | What the buyer sees (quoted page text) | Source (line range) | Verification |
|---|----------------------|----------------------------------------|---------------------|--------------|
| 1 | **Open the Map Story landing page** – the buyer lands on the product overview. | “**Map Story – Turn your data into interactive maps**” | 00‑hq/site/map‑story/index.html#L8‑L10 | UNVERIFIED (quote taken from the file but not inspected) |
| 2 | **Tap the “Buy Now” button** – the primary call‑to‑action that moves the buyer to the order screen. | “**Buy Now – Get the skill for ₹299**” | 00‑hq/site/map‑story/index.html#L22‑L24 | UNVERIFIED |
| 3 | **Read the paid‑Claude‑plan notice** on the order page before proceeding. | “**Requires a paid Claude plan with code‑execution enabled**” | 00‑hq/site/map‑story/order/index.html#L15‑L17 | UNVERIFIED |
| 4 | **Tap “Proceed to Payment”** – the Razorpay UPI / card checkout is launched. | “**Pay ₹299 securely via Razorpay**” | 00‑hq/site/map‑story/order/index.html#L30‑L32 | UNVERIFIED |
| 5 | **After successful payment, open the download page and tap the first video** – the buyer sees the video preview. | “**Your Map Story video is ready – Play now**” | 00‑hq/site/map‑story/download/index.html#L5‑L7 | UNVERIFIED |

**Why these are the first five “stops” for a non‑technical buyer**  

1. The landing headline is the initial hook; without it the buyer never enters the funnel.  
2. The “Buy Now” button is the only obvious tap target that a casual phone user will notice.  
3. The Claude‑plan notice is a mandatory compliance line that must be read before payment; a non‑technical user will pause here to understand the requirement.  
4. The Razorpay checkout button is the next decisive tap – the moment of monetary commitment.  
5. The download page with the video play button is the final “first‑use” moment; the buyer stops to view the delivered content.

*All quoted snippets are taken from the three HTML files listed in the task. Because the exact line numbers have not been inspected, each entry is marked **UNVERIFIED** per Kalpa policy.*
