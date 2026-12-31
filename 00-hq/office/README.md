# The private office page

The CEO Room and the Kingdom game on one private address, kept fresh by a timer. No Claude session is needed to run it.
It runs on Cloudflare's free plan as its own Worker, `kalpa-office`. It is not part of the public site and uses no site deploy.

**State on 31 Dec 2026:** Akhil gave his go that day; the `office` workflow puts it up and keeps it fresh.

## Who can open it
- Every address answers "not found" until a device opens the private door address once. That address goes only to Akhil's private Telegram chat.
- Sign-in is a link or a code in the same chat: valid 10 minutes, used once, few tries. A device stays signed in 30 days.
- This repo is public. Keep the door address, the keys, the company's targets and any sales figure out of it, and out of run logs.

## What fills it
`.github/workflows/office.yml` runs every 2 hours. It builds the numbers from the repo's own files and GitHub's run list, then sends them.
`builds.json` holds the plain names of older builds. `facts.py` checks three things each time instead of trusting old lists: Akhil's own steps (sorted in `his_steps.json`; a new `C` step that
nobody has sorted counts as "now"), the launch readiness board, and which live pay pages take money (first runs of the day only).
It never deletes a row, and it can't touch Akhil's quest marks or the private targets. Until the page is up it changes nothing.

## How the brain plays
All calls carry `Authorization: Bearer <OFFICE_BRAIN_KEY>`.

| Call | What it does |
|---|---|
| `GET /brain/quests` | The brain's own open quests, best first, each with its state and the proof it needs. |
| `POST /brain/mark` with `{id, s, note, proof}` | Marks one quest. The page checks the proof itself and refuses a mark without it. |

Proof is one of three kinds, set per quest in `quests.json`:
- `pr`: a merged pull request whose title or text says `quest <id>`.
- `file`: a file on main, inside the named folder, that holds the named words.
- `page`: one of our own pages that shows the named words.

`play.py` takes the brain's turn after each refresh, with no Claude: finished work gets claimed, unfinished work stays open. Quest jobs go on
the open work list as `QUEST-<id>`, for the free teams or the free builder.

A quest that needs Akhil turns to "looks finished" and waits for his tap. The brain is refused on quests marked `sir`, `locked` or `parked`.

## Putting it up, after Akhil's go
1. Merge. No new secret is needed: the brain's key is made from the bot's own key in each run. If the bot's key changes, deploy again.
2. Run the `office` workflow on main with action `deploy`. The door address arrives on Telegram.
3. Import the game's history and the private targets into the `office_docs` and `office_datasets` tables. The rows are kept outside this repo.
4. Run `office` again with action `refresh`, then open both pages on a phone and a computer.

## Tests
```
node --no-warnings 00-hq/office/tests/test.mjs        # strangers, sign-in, sign-out, brain proof rules
python3 00-hq/office/tests/test_play.py               # the brain claims only finished work
python3 00-hq/office/tests/test_refresh.py            # what the numbers may contain, which rows may be written
node 00-hq/office/tests/look.cjs seed.json OUT        # every tab in a real browser; runs on each pull request
```
