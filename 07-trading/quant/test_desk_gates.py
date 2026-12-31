"""Tests for b7 Gold Quant Desk promotion gates and 7-factor XAU/USD research filters."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import desk_gates as G  # noqa: E402


def good_ctx(**over):
    base = dict(
        dxy_trend="down", us10y_trend="down", fed_stance="dovish",
        liquidity_sweep=True, session="OVERLAP", mins_to_high_event=180,
        event_name="CPI", atr_ratio=1.15, adr_used_pct=45.0,
        xau_dxy_corr=-0.68, direction="long",
    )
    base.update(over)
    return G.GoldMarketContext(**base)


class TestDeskGates(unittest.TestCase):
    def test_clean_london_ny_overlap_long_passes(self):
        r = G.evaluate_seven_factors(good_ctx())
        self.assertTrue(r["allow_trade"])
        self.assertEqual(r["regime"], "PULLBACK")
        self.assertEqual(r["macro_score"], 3)

    def test_event_blackout_blocks_fomc_and_cpi(self):
        r = G.evaluate_seven_factors(good_ctx(event_name="FOMC", mins_to_high_event=15))
        self.assertFalse(r["allow_trade"])
        self.assertTrue(any("event_blackout" in b for b in r["blocks"]))

    def test_asian_low_vol_and_no_sweep_blocked(self):
        r = G.evaluate_seven_factors(good_ctx(session="ASIAN", atr_ratio=0.65, liquidity_sweep=False))
        self.assertFalse(r["allow_trade"])
        self.assertIn("asian_low_vol_chop", r["blocks"])
        self.assertIn("no_liquidity_sweep_confirmation", r["blocks"])

    def test_exhausted_adr_blocks_chasing(self):
        r = G.evaluate_seven_factors(good_ctx(adr_used_pct=105.0))
        self.assertFalse(r["allow_trade"])
        self.assertEqual(r["regime"], "EXHAUSTED_NO_TRADE")

    def test_holdout_to_incubation_to_library_promotion(self):
        card = {
            "stage": "HOLD_OUT", "rationale": "London/NY sweep + macro alignment",
            "no_trade_rules": ["CPI/NFP/FOMC +/-30m", "ADR>=95%"],
            "oos_trades": 120, "spread_and_slippage_modeled": True,
            "oos_profit_factor": 1.62, "max_drawdown_pct": 7.4,
            "verifier_conforms": True, "incubation_days": 0,
        }
        r1 = G.evaluate_desk_promotion(card)
        self.assertTrue(r1["approved"])
        self.assertEqual(r1["next_stage"], "INCUBATION")

        card["stage"] = "INCUBATION"
        self.assertFalse(G.evaluate_desk_promotion(card)["approved"])  # needs 14d
        card["incubation_days"] = 21
        r2 = G.evaluate_desk_promotion(card)
        self.assertTrue(r2["approved"])
        self.assertEqual(r2["next_stage"], "LIBRARY")

    def test_overfit_or_unverified_card_rejected(self):
        bad = {"stage": "HOLD_OUT", "oos_trades": 25, "oos_profit_factor": 1.1, "max_drawdown_pct": 19.0}
        r = G.evaluate_desk_promotion(bad)
        self.assertFalse(r["approved"])
        self.assertGreaterEqual(len(r["reasons"]), 4)


if __name__ == "__main__":
    unittest.main()
