import datetime as dt, json, urllib.error
import pytest
import alerts

D = dt.date
ROW = {"exam": "gate-2027", "name": "GATE 2027", "event": "Exam", "date": "2027-02-06", "source": "https://gate2027.iitm.ac.in/important_dates", "checked": "2026-12-04"}


def write(tmp_path, rows):
    p = tmp_path / "d.json"; p.write_text(json.dumps(rows, ensure_ascii=False)); return str(p)


class Resp:
    status = 200
    def __enter__(self): return self
    def __exit__(self, *a): return False


def test_real_dates_file_is_valid_and_official():
    rows = alerts.load(alerts.HERE / "dates.json")
    assert rows and all(r["source"].startswith("https://") for r in rows)


def test_due_only_on_7_3_1_days():
    rows = [dict(ROW, date=D(2027, 2, 6), checked=D(2026, 12, 4))]
    for today, n in [(D(2027, 1, 30), 7), (D(2027, 2, 3), 3), (D(2027, 2, 5), 1)]:
        assert [x[1] for x in alerts.due(rows, today)] == [n]
    for today in (D(2027, 1, 31), D(2027, 2, 6), D(2027, 2, 7), D(2026, 12, 4)):
        assert alerts.due(rows, today) == []


@pytest.mark.parametrize("bad", [
    {"exam": "no-such-exam"}, {"date": "06-02-2027"}, {"source": "http://x.in"}, {"event": ""},
    {"name": "A" * 500}, {"checked": None}, {"event": "<script>" * 30},
])
def test_bad_rows_stop_the_run(tmp_path, bad):
    with pytest.raises(ValueError):
        alerts.load(write(tmp_path, [dict(ROW, **bad)]))


def test_not_a_list_and_too_many_rows(tmp_path):
    with pytest.raises(ValueError):
        alerts.load(write(tmp_path, {"a": 1}))
    with pytest.raises(ValueError):
        alerts.load(write(tmp_path, [ROW] * 501))


def test_five_languages_and_tomorrow_form():
    r = dict(ROW, name="పరీక్ష 🎓 " + "x" * 50, date=D(2027, 2, 6))
    t = alerts.text(r, 1, alerts.LANGS)
    for word in ("tomorrow", "రేపే", "कल", "repe", "kal hai"):
        assert word in t
    assert "7 days" in alerts.text(r, 7, ("en",))


def test_test_mode_refuses_channels_and_missing_chat(tmp_path):
    p = write(tmp_path, [ROW])
    assert alerts.main(["--test", "--dates", p, "--today", "2026-12-04"], env={"CEO_CHAT_ID": "-100123"}) == 2
    assert alerts.main(["--test", "--dates", p, "--today", "2026-12-04"], env={}) == 2


def test_channel_needs_go_and_its_own_channel(tmp_path):
    p = write(tmp_path, [ROW])
    a = ["--channel", "--dates", p, "--today", "2027-01-30"]
    assert alerts.main(a, env={"EXAM_CHANNEL_ID": "-1"}) == 2
    assert alerts.main(a, env={"EXAM_ALERTS_GO": "1", "EXAM_CHANNEL_ID": "-1", "TELEGRAM_CHAT_ID": "-1"}) == 2
    assert alerts.main(a, env={"EXAM_ALERTS_GO": "1"}) == 2


def test_test_send_goes_to_private_chat_only(tmp_path):
    p, seen = write(tmp_path, [ROW]), []
    def opener(req, timeout):
        seen.append(json.loads(req.data)); assert timeout <= 30; return Resp()
    rc = alerts.main(["--test", "--dates", p, "--today", "2026-12-04"], env={"TELEGRAM_BOT_TOKEN": "t", "CEO_CHAT_ID": "42"}, opener=opener)
    assert rc == 0 and len(seen) == 1 and seen[0]["chat_id"] == "42" and "[TEST" in seen[0]["text"]


def test_no_token_is_dry_run(tmp_path, capsys):
    p = write(tmp_path, [ROW])
    assert alerts.main(["--test", "--dates", p, "--today", "2026-12-04"], env={"CEO_CHAT_ID": "42"}) == 0
    assert "dry run" in capsys.readouterr().out


def test_send_retries_5xx_then_gives_up_and_stops_on_4xx():
    calls = []
    def flaky(req, timeout):
        calls.append(1); raise urllib.error.HTTPError(req.full_url, 502, "x", {}, None)
    assert alerts.send("t", "1", "m", tries=3, wait=0, opener=flaky) == 0 and len(calls) == 3
    calls.clear()
    def bad(req, timeout):
        calls.append(1); raise urllib.error.HTTPError(req.full_url, 403, "x", {}, None)
    assert alerts.send("t", "1", "m", tries=3, wait=0, opener=bad) == 403 and len(calls) == 1


def test_bad_lang_rejected(tmp_path):
    assert alerts.main(["--lang", "fr", "--dates", write(tmp_path, [ROW])], env={}) == 2
