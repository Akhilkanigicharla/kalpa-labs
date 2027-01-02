#!/usr/bin/env python3
"""Is the n8n that sends the notes up? The main n8n runs on Oracle; the one on Render is only the backup.

1 Jan 2027: the watchdog asked the backup, and said "n8n is DOWN" four times on 31 Dec and 1 Jan, while the main n8n was
healthy and sent every note. Render had paused its free services until the new month. So only the main one raises the alarm now.
Use: n8n_watch.py MAIN BACKUP   MAIN = docker's word for the main n8n's health (empty = no answer), BACKUP = HTTP code of the backup.
"""
import sys

ASLEEP = {"000", "502", "503", "504"}   # paused for the month, asleep or still waking: normal for Render's free plan


def verdict(main, backup):
    """(ok, text). ok False = tell Akhil. The backup alone never raises the alarm."""
    main, backup = main.strip(), backup.strip()
    note = ("the backup answers" if backup in {"200", "429"} else
            "the backup is paused or asleep" if backup in ASLEEP else f"the backup answered HTTP {backup or 'nothing'}")
    if main == "healthy":
        return True, f"Main n8n is up; {note}."
    if main == "starting":
        return True, f"Main n8n is just starting; {note}."
    what = f"says '{main}'" if main else "gives no answer"
    return False, (f"⚠️ Kalpa's main n8n on Oracle {what}; {note}. "
                   "Fix: Actions → n8n-oracle-deploy → Run workflow.")


if __name__ == "__main__":
    good, text = verdict(*(sys.argv[1:] + ["", ""])[:2])
    print(text)
    sys.exit(0 if good else 1)
