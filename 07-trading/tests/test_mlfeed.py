"""A481: the ML check feed parses the EA's real log format and never sends login details."""
import importlib.util
import json
import os
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("mlfeed", HERE.parent / "ea" / "cloud" / "kalpa_mlfeed.py")
feed = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(feed)

# lines in the exact format of CLogger.Write: "%s %s [%-12s] %s" with LevelString "[INFO]    "
L = [
    "[INFO]     2026.12.11 01:21:05 [LOGGER      ] === EA BOOT ===  {version=1.0.0 build=2026.12.11 symbol=XAUUSD}",
    "[INFO]     2026.12.11 01:21:07 [MIX         ] Mix engine init: 32 strategies, risk 0.50%, open-risk cap 2.0%, lot cap 2.00, min stop 1.50, dry_run=0, ready=1",
    "[INFO]     2026.12.11 01:21:07 [MIX         ] ML gate: 14 closed mix trades loaded for the track-record inputs",
    "[INFO]     2026.12.11 10:00:02 [MIX         ] DonchH1 ML p=0.412 base=0.455 news file not ready: 23 inputs -> skip",
    "[INFO]     2026.12.11 11:00:02 [MIX         ] PullM30 ML p=0.611 base=0.480 news(0.42 -0.10 1.35) -> take",
    "[INFO]     2026.12.11 11:00:02 [MIX         ] PullM30 BUY market lot=0.20 sl=2651.30 tp=2670.10 ok=1 rc=10009",
    "[INFO]     2026.12.11 12:00:03 [MIX         ] DonchM30 ML inputs not ready: skipped",
    "[INFO]     2026.12.11 13:00:03 [MIX         ] DonchH1 BUY market lot=0.10 sl=2640.00 no tp ok=1 rc=10009",
    "[INFO]     2026.12.11 14:30:00 [MIX         ] PullM30 closed pnl=-50.25 R=-1.00",
    "[INFO]     2026.12.11 14:31:00 [MIX         ] VpH1 skipped: spread too wide",
    "[INFO]     2026.12.11 14:32:00 [MIX         ] skip: day room (balance 9800.00, open risk 50.00, new 50.00, day start 9900.00)",
    "[INFO]     2026.12.11 14:33:00 [MIX         ] ObH1 skipped by brain: score 0.4100 < 0.5000",
    "[INFO]     2026.12.11 14:34:00 [MIX         ] gate closed: Friday cut-off",
    "[INFO]     2026.12.11 14:35:00 [TIMER       ] Heartbeat OK",
    "garbage line",
]


def test_ml_lines():
    a = feed.parse_line(L[3], 7200)
    assert a[0] == "gold_ml_decision"
    p = a[1]
    assert (p["strategy"], p["p"], p["base"], p["decision"], p["inputs"], p["news_used"]) == ("DonchH1", 0.412, 0.455, "skip", 23, False)
    assert p["margin"] == -0.043 and p["time_utc"] == "2026-12-11T08:00:02Z" and "not ready" in p["news_note"]
    b = feed.parse_line(L[4], 7200)[1]
    assert (b["decision"], b["inputs"], b["news_t1"], b["news_t5"], b["news_vol"]) == ("take", 26, 0.42, -0.10, 1.35)
    c = feed.parse_line(L[6], 7200)[1]
    assert c["decision"] == "not_ready"


def test_orders_closes_skips_boot():
    o = feed.parse_line(L[5], 7200)
    assert o[0] == "gold_order" and o[1]["side"] == "BUY" and o[1]["ok"] and o[1]["rc"] == 10009 and o[1]["sl"] == 2651.30
    assert feed.parse_line(L[7], 7200)[1]["strategy"] == "DonchH1"
    cl = feed.parse_line(L[8], 7200)
    assert cl[0] == "gold_close" and cl[1]["pnl"] == -50.25 and cl[1]["r"] == -1.0
    stages = [feed.parse_line(x, 7200)[1]["stage"] for x in L[9:13]]
    assert stages == ["order_check", "risk_room", "brain", "trading_gate"]
    assert feed.parse_line(L[0], 7200)[1]["what"] == "ea_boot"
    assert feed.parse_line(L[1], 7200)[1]["strategies"] == 32
    assert feed.parse_line(L[2], 7200)[1]["closed_trades"] == 14
    assert feed.parse_line(L[13], 7200) is None and feed.parse_line(L[14], 7200) is None


def _setup(tmp_path, monkeypatch, log_lines, ini_extra=""):
    files = tmp_path / "MQL5" / "Files"
    files.mkdir(parents=True)
    (tmp_path / "MQL5" / "Presets").mkdir()
    (tmp_path / "MQL5" / "Presets" / "Demo_v14_E8rules_10K.set").write_text("inp_MixMLGate=true\ninp_MixMLNews=true\ninp_DryRun=false\n")
    (files / "EA_XAUUSD_log.txt").write_text("\n".join(log_lines) + "\n", encoding="latin-1")
    ini = tmp_path / "kalpa_start.ini"
    ini.write_text("[Common]\nLogin=12348906\nPassword=SECRETpass1\nServer=MetaQuotes-Demo\n[StartUp]\nExpertParameters=Demo_v14_E8rules_10K.set\n" + ini_extra)
    monkeypatch.setattr(feed, "FILES", str(files))
    monkeypatch.setattr(feed, "INI", str(ini))
    monkeypatch.setattr(feed, "STATE", str(tmp_path / "state"))
    return files


def test_run_sends_no_secrets_and_tracks_position(tmp_path, monkeypatch):
    files = _setup(tmp_path, monkeypatch, L)
    sent = []
    monkeypatch.setattr(feed, "send", lambda ev, dry: sent.append(ev) or True)
    assert feed.main([]) == 0
    blob = json.dumps(sent)
    for secret in ("12348906", "SECRETpass1", "MetaQuotes-Demo", "Password", "Login"):
        assert secret not in blob
    names = [e["event"] for e in sent[0]]
    assert names.count("gold_ml_decision") == 3 and names[-1] == "gold_status"
    st = sent[0][-1]["properties"]
    assert st["preset"] == "Demo_v14_E8rules_10K.set" and st["MixMLGate"] is True and st["MixMLNews"] is True
    assert st["hb"] == "missing" and st["news"] == {"exists": False}
    # second run: nothing new except the status event
    sent.clear()
    assert feed.main([]) == 0
    assert [e["event"] for e in sent[0]] == ["gold_status"]
    # an appended line is picked up; uuids are stable per line (PostHog dedupes a re-send)
    with open(files / "EA_XAUUSD_log.txt", "a", encoding="latin-1") as f:
        f.write(L[4] + "\n")
    sent.clear()
    feed.main([])
    assert [e["event"] for e in sent[0]] == ["gold_ml_decision", "gold_status"]


def test_failed_send_keeps_position(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, L[:5])
    monkeypatch.setattr(feed, "send", lambda ev, dry: False)
    assert feed.main([]) == 1
    calls = []
    monkeypatch.setattr(feed, "send", lambda ev, dry: calls.append(ev) or True)
    feed.main([])
    assert sum(e["event"] == "gold_ml_decision" for e in calls[0]) == 2


def test_rotation_reads_rest_of_old_file(tmp_path, monkeypatch):
    files = _setup(tmp_path, monkeypatch, L[:4])
    monkeypatch.setattr(feed, "send", lambda ev, dry: True)
    feed.main([])
    with open(files / "EA_XAUUSD_log.txt", "a", encoding="latin-1") as f:
        f.write(L[4] + "\n")
    os.rename(files / "EA_XAUUSD_log.txt", files / "EA_XAUUSD_log_20261211_120000.txt")
    (files / "EA_XAUUSD_log.txt").write_text(L[8] + "\n", encoding="latin-1")
    got = []
    monkeypatch.setattr(feed, "send", lambda ev, dry: got.append(ev) or True)
    feed.main([])
    assert [e["event"] for e in got[0]] == ["gold_ml_decision", "gold_close", "gold_status"]


def test_heartbeat_offset(tmp_path, monkeypatch):
    files = _setup(tmp_path, monkeypatch, L[:1])
    hb = files / "EA_XAUUSD_heartbeat.txt"
    import datetime as dt
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)
    srv = now + dt.timedelta(hours=2, seconds=-20)
    hb.write_text(f"ALIVE state=STATE_RUNNING equity=9822.56 suspend=SUSPEND_NONE time={srv:%Y.%m.%d %H:%M:%S}\n")
    props, off = feed.heartbeat(now)
    assert off == 7200 and props["equity"] == 9822.56 and props["state"] == "STATE_RUNNING"


SPACED = [
    "[INFO]     2026.12.11 11:00:02 [MIX         ] EMT M5 ML p=0.611 base=0.480 news(0.42 -0.10 1.35) -> take",
    "[INFO]     2026.12.11 11:00:03 [MIX         ] EMT M5 SELL market lot=0.04 sl=2701.30 tp=2690.10 ok=1 rc=10009",
    "[INFO]     2026.12.11 11:06:00 [MIX         ] EMT M5 closed pnl=14.80 R=0.52",
    "[INFO]     2026.12.11 11:10:00 [MIX         ] Donchian M30 skipped: min lot 0.01 risks 21.40 > 1.5 x budget 9.80 (stop 21.40)",
    "[INFO]     2026.12.11 11:11:00 [MIX         ] MSNR qm long H1 skipped by brain: score 0.4100 < 0.5000",
    "[INFO]     2026.12.11 11:12:00 [MIX         ] DRY-RUN Pullback M15 BUY market lot=0.01 sl=2650.00 tp=2660.00 (not sent)",
]


def test_strategy_names_with_spaces():
    """11 Dec: the real names have spaces ("EMT M5"); v1 dropped all those lines, so the first trade never reached the page."""
    got = [feed.parse_line(x, 7200) for x in SPACED]
    assert [g[0] for g in got] == ["gold_ml_decision", "gold_order", "gold_close", "gold_skip", "gold_skip", "gold_order"]
    assert got[0][1]["strategy"] == "EMT M5" and got[0][1]["decision"] == "take"
    assert got[1][1]["strategy"] == "EMT M5" and got[1][1]["side"] == "SELL" and got[1][1]["lot"] == 0.04
    assert got[2][1]["pnl"] == 14.80 and got[2][1]["r"] == 0.52
    assert got[3][1]["stage"] == "min_lot" and got[3][1]["strategy"] == "Donchian M30" and got[3][1]["reason"].startswith("min lot")
    assert got[4][1]["stage"] == "brain" and got[4][1]["strategy"] == "MSNR qm long H1"
    assert got[5][1]["dry_run"] and got[5][1]["strategy"] == "Pullback M15"


def test_backfill_resends_only_named_lines(tmp_path, monkeypatch):
    files = _setup(tmp_path, monkeypatch, L[:3] + SPACED)
    # a state written by v1: position at the end, no "v"
    import json as _j
    (tmp_path / "state").mkdir()
    size = (files / "EA_XAUUSD_log.txt").stat().st_size
    ino = (files / "EA_XAUUSD_log.txt").stat().st_ino
    (tmp_path / "state" / "mlfeed.json").write_text(_j.dumps({"pos": {"ino": ino, "off": size}}))
    got = []
    monkeypatch.setattr(feed, "send", lambda ev, dry: got.append(ev) or True)
    feed.main([])
    names = [e["event"] for e in got[0]]
    assert "gold_boot" not in names                      # sent by v1 already
    assert names.count("gold_ml_decision") == 1 and names.count("gold_close") == 1 and names[-1] == "gold_status"
    got.clear()
    feed.main([])                                         # once only
    assert [e["event"] for e in got[0]] == ["gold_status"]


def test_brain_all_lines_v15():
    """17 Dec: the v1.5 brain logs 'ML brain BUY p=.. cut=..'; the feed missed them from 12 Dec."""
    f = feed
    ev, pr = f.parse_line("[INFO]     2026.12.17 19:38:00 [MIX         ] Williams breakout ML brain BUY p=0.624 cut=0.513 -> take", 7200)
    assert ev == "gold_ml_decision" and pr["strategy"] == "Williams breakout" and pr["side"] == "BUY" and pr["decision"] == "take"
    assert pr["p"] == 0.624 and pr["base"] == 0.513 and pr["margin"] == 0.111
    ev, pr = f.parse_line("[INFO]     2026.12.17 20:30:00 [MIX         ] EMT M5 ML brain SELL p=0.706 cut=0.740 -> skip", 7200)
    assert pr["strategy"] == "EMT M5" and pr["decision"] == "skip"
    ev, pr = f.parse_line("[INFO]     2026.12.17 20:35:00 [MIX         ] Volume profile H1 ML brain SELL p=0.300 cut=0.427 -> would skip, watching only (its skips lost money in the replay)", 7200)
    assert pr["strategy"] == "Volume profile H1" and pr["decision"] == "watch"
    ev, pr = f.parse_line("[INFO]     2026.12.17 20:40:00 [MIX         ] EMT M5 ML brain inputs not ready: skipped", 7200)
    assert ev == "gold_ml_decision" and pr["decision"] == "not_ready" and pr["strategy"] == "EMT M5"
