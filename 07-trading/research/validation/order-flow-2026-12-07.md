# A436: order flow for the gold brain (rules written before any result)

Akhil, 7 Dec 2026: "Use order flow concept ... use order flow to study along with existing things". Research only, not investment advice.

## 0. Rules (pushed before the data is read)

**What order flow can mean for spot gold:** spot XAU/USD trades between dealers with no central tape, so true traded volume and aggressor side (footprint, delta) do not exist for it. The free data that comes closest: tick quotes with best bid/ask sizes, 24 May 2021 to 24 May 2026 (Hugging Face `CarlosSilva1/xauusd-ticks`, CC-BY-4.0, 176 files, 2.65 GB; attribution: dataset author CarlosSilva1). Quote sizes are resting liquidity, not trades; the proxies below are the standard retail substitutes and are named as proxies.

**Proxies, per M1 bar in server time (New York + 7 h), from ticks:**
- tick count (activity);
- tick delta: sum over ticks of the sign of the mid-price change (tick rule);
- quote imbalance: mean of (bid size - ask size) / (bid size + ask size);
- mean spread.

**Trials (557 and 558):**
1. *Order flow as extra inputs to the ML grade (A429 ensemble):* on the v1.0.1 + Williams trades entered from 1 Jul 2021 to 24 May 2026, at entry (data strictly before the entry minute): side-signed tick delta over the last 60 minutes and last 15 minutes (each divided by the tick count), side-signed quote imbalance over the last 60 minutes, tick count of the last 60 minutes divided by its 20-day median. Walk-forward by year (train on trades closed before 1 January; first test year 2023). Pass: weighted within-strategy AUC with the order-flow inputs at least 0.02 above the same model without them, and above all 5 shuffled-label controls.
2. *Order-flow continuation strategy (standalone):* at each H1 close, z = (60-minute tick delta) / its own 20-day standard deviation; z > 2 buy, z < -2 sell, at the next minute's open; stop 2 x ATR(14) of H1; exit 4 hours later; gates and costs as A408 (spread $0.20). Pass rule A401 adapted to five years: at least 200 trades; average R above zero before and after 1 Jan 2024, in the last two years, and at doubled spread.

**What ships:** a pass in trial 1 earns a money test (funded simulator, A435 settings) in a new item; a pass in trial 2 earns a step-2 test like A433. Neither changes the EA in this item. MetaTrader 5 has tick data and quote sizes per broker, so a passing proxy can be computed in the EA later.

**Known limits:** five years only; the proxies come from one data feed (likely Dukascopy) that differs from the broker the EA runs on; quote sizes are not trades.
