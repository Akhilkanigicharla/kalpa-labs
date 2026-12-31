# OW-gold-reel-setup-rules · Write down exact rules for the gold reel setups

_Agent: Kalpa · model gemma-4-26b-a4b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-27T04:54:01Z · status: waits for the free editor (closer.py)_

**Assumptions**
- Data source: XAUUSD OHLCV.
- Logic applies to closed candles only.
- "R" refers to the risk-to-reward ratio.
- All rules are for algorithmic logic definition.

**1. Harmonic Patterns (Gartley/Bat Logic)**
- Timeframe: H1.
- Step 1: Identify X-A-B-C-D swing points.
- Step 2: Verify B-point is 0.618 of XA (±0.05).
- Step 3: Verify D-point is 0.786 of XA.
- Entry: Close of candle at D point.
- Stop: Price below X point.
- Target: 0.382 Fibonacci extension of CD.
- No trade: Ratios deviate > 0.05 from target.
- Sources: BabyPips, Scott Carney.
- Disagreement: Tolerance levels for Fibonacci ratios.

**2. Chart Patterns (Head and Shoulders)**
- Timeframe: H1.
- Step 1: Identify Left Shoulder, Head, and Right Shoulder.
- Step 2: Draw neckline through the two swing lows.
- Entry: Close of candle breaking neckline.
- Stop: Price above Right Shoulder.
- Target: Vertical distance from Head to Neckline.
- No trade: Neckline slope exceeds 45 degrees.
- Sources: Investopedia, TradingView.
- Disagreement: Whether to use swing lows or candle closes for neckline.

**3. Fibonacci Pullback**
- Timeframe: M30.
- Step 1: Identify recent trend swing high and low.
- Step 2: Draw Fibonacci retracement.
- Entry: Close of candle at 0.618 retracement level.
- Stop: Price below 0.786 retracement level.
- Target: Previous swing high/low.
- No trade: Candle closes below 0.786.
- Sources: BabyPips, Technical Analysis textbooks.
- Disagreement: The "Golden" level (0.5 vs 0.618).

**4. Candle Range Theory (CRT)**
- Timeframe: M15.
- Step 1: Mark High/Low of anchor candle (e.g., London Open).
- Step 2: Identify expansion from that range.
- Entry: Close of candle breaking anchor range.
- Stop: Midpoint of anchor candle.
- Target: 2x anchor range height.
- No trade: Anchor candle > 1% of daily ATR.
- Sources: ICT concepts, SMC forums.
- Disagreement: The specific time window for the anchor candle.

**5. Sniper Entries (Volume/Momentum)**
- Timeframe: M5.
- Step 1: Identify low-volatility consolidation.
- Step 2: Identify volume spike > 2x average.
- Entry: Close of breakout candle.
- Stop: Low of breakout candle.
- Target: Next liquidity level.
- No trade: Breakout candle wick > 50% of body.
- Sources: Price Action manuals, TradingView.
- Disagreement: The multiplier for "significant" volume.

Logic defined.
