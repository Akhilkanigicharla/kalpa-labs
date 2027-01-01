# OW-first-rnd-revenue-modeller · Revenue modeller (R&D (money research)): How many buyers pay back one hour of work, product by product

_Agent: Kalpa · model openai/gpt-oss-20b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2027-01-01T00:54:37Z · status: waits for the free editor (closer.py)_

```json
{
  "assumptions": "Assumes 1 hour of work = ₹10,000 and a 2% fee – both UNVERIFIED.",
  "products": [
    {
      "product": "Map Story skill",
      "price_inr": 299,
      "payment_fee_percent": 2,
      "net_price_inr": 293.02,
      "buyers_needed": 35,
      "status": "Pay in India link available; requires paid Claude plan with code execution turned on.",
      "owner": "Akhil",
      "notes": "On sale today in India."
    },
    {
      "product": "Chart Story skill",
      "price_inr": 299,
      "payment_fee_percent": 2,
      "net_price_inr": 293.02,
      "buyers_needed": 35,
      "status": "Pay in India link available; requires paid Claude plan with code execution turned on.",
      "owner": "Akhil",
      "notes": "On sale today in India."
    },
    {
      "product": "Both‑skills bundle",
      "price_inr": 499,
      "payment_fee_percent": 2,
      "net_price_inr": 489.02,
      "buyers_needed": 21,
      "status": "Pay in India link available; requires paid Claude plan with code execution turned on.",
      "owner": "Akhil",
      "notes": "On sale today in India."
    },
    {
      "product": "Made‑for‑you video",
      "price_inr": 499,
      "payment_fee_percent": 2,
      "net_price_inr": 489.02,
      "buyers_needed": 21,
      "status": "Pay in India link available; no Claude plan needed.",
      "owner": "Akhil",
      "notes": "On sale today in India."
    },
    {
      "product": "BotBhai Starter pack",
      "price_inr": 999,
      "payment_fee_percent": 2,
      "net_price_inr": 979.02,
      "buyers_needed": 11,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Buyers_needed covers setup revenue only; recurring fees not included."
    },
    {
      "product": "BotBhai Lite",
      "price_inr": 1999,
      "payment_fee_percent": 2,
      "net_price_inr": 1959.02,
      "buyers_needed": 6,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Buyers_needed covers setup revenue only; recurring fees not included."
    },
    {
      "product": "BotBhai Standard",
      "price_inr": 2999,
      "payment_fee_percent": 2,
      "net_price_inr": 2939.02,
      "buyers_needed": 4,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Buyers_needed covers setup revenue only; recurring fees not included."
    },
    {
      "product": "BotBhai Pro",
      "price_inr": 9999,
      "payment_fee_percent": 2,
      "net_price_inr": 9799.02,
      "buyers_needed": 2,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Buyers_needed covers setup revenue only; recurring fees not included."
    },
    {
      "product": "Exam kit",
      "price_inr": 199,
      "payment_fee_percent": 2,
      "net_price_inr": 195.02,
      "buyers_needed": 52,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Not on sale yet."
    },
    {
      "product": "Exam bundle",
      "price_inr": 499,
      "payment_fee_percent": 2,
      "net_price_inr": 489.02,
      "buyers_needed": 21,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Not on sale yet."
    },
    {
      "product": "Agent template",
      "price_inr": 299,
      "payment_fee_percent": 2,
      "net_price_inr": 293.02,
      "buyers_needed": 35,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Not on sale yet."
    },
    {
      "product": "Kalpa Photo Studio",
      "price_inr": 99,
      "payment_fee_percent": 2,
      "net_price_inr": 97.02,
      "buyers_needed": 104,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Not on sale yet."
    },
    {
      "product": "Telugu naming kit",
      "price_inr": 199,
      "payment_fee_percent": 2,
      "net_price_inr": 195.02,
      "buyers_needed": 52,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Not on sale yet."
    },
    {
      "product": "Kalpa QR shop stand",
      "price_inr": 399,
      "payment_fee_percent": 2,
      "net_price_inr": 391.02,
      "buyers_needed": 26,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Not on sale yet."
    },
    {
      "product": "Kalpa QR Pro",
      "price_inr": 199,
      "payment_fee_percent": 2,
      "net_price_inr": 195.02,
      "buyers_needed": 52,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Not on sale yet."
    },
    {
      "product": "SearchMyAIChats Pro",
      "price_inr": 199,
      "payment_fee_percent": 2,
      "net_price_inr": 195.02,
      "buyers_needed": 52,
      "status": "opens soon",
      "owner": "Akhil",
      "notes": "Not on sale yet."
    }
  ],
  "verdict": {
    "decision": "go",
    "reason": "All listed products can reach the ₹10,000 target with the computed buyers needed."
  },
  "note": "List is partial; missing Tab Lifeboat Pro, Bhasha Kids pack, setup-call tier, institute exam kits."
}
```
