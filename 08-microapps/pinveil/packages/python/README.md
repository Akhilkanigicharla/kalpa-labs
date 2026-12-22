# pinveil (Python)

Server library for PinVeil, Python 3.9+, standard library only. Your secret key stays on your server.
Contract: `../../spec/API.md`.

## Quickstart (5 lines)
```python
import os; from pinveil import PinVeil
pv = PinVeil(os.environ["PINVEIL_SECRET_KEY"])
pv.accounts.set("cust_42", "4821")                         # once, when the customer picks a PIN
s = pv.sessions.create(user="cust_42", mode="shuffle")     # send s["session"] and s["token"] to the browser
pv.verify(s["session"])["result"]                          # after the pad says done: "match" | "no_match" | "locked"
```
Trust only `verify()`; the browser's "done" event carries no result. `verify()` answers once per session.

## Install
Not on PyPI yet: `pip install ./packages/python`.

## API
`accounts.set(user, pin)`, `accounts.delete(user)`, `accounts.unlock(user)` · `sessions.create(user, mode, metadata)` ·
`verify(session)` · `events.list(limit, starting_after)`, `events.all()` · `verify_webhook(raw_body, header, secret, tolerance=300)`
(also `pv.webhooks.verify`).

## Webhooks (Flask)
```python
@app.post("/pinveil/webhook")
def hook():
    try: event = verify_webhook(request.get_data(), request.headers.get("PinVeil-Signature"), os.environ["PINVEIL_WEBHOOK_SECRET"])
    except SignatureVerificationError: return "", 400
    return "", 200
```
Pass the raw body bytes. Constant-time compare; signatures older than 300 s are refused.

## Errors
`PinVeilError` (`code`, `status`, `message`, `retry_after_s`) and subclasses `InvalidRequestError` (e.g. `weak_pin`),
`AuthenticationError`, `PlanLimitError`, `NotFoundError`, `LockedError`, `RateLimitError`, `ApiError`,
`ConnectionError`, `SignatureVerificationError`. Safe calls are retried twice with backoff; `verify` is never
repeated after a network error (it is read-once).

## Develop
`python3 -m pytest -q` (or `python3 -m unittest discover -s tests`). Licence: UNLICENSED (Kalpa Labs).
