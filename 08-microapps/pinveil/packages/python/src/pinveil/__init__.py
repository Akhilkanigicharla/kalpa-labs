"""PinVeil server library (spec/API.md "Business server routes" and "Webhooks").

Standard library only. The secret key stays on your server; the browser gets only `session` and `token`.

    from pinveil import PinVeil
    pv = PinVeil(os.environ["PINVEIL_SECRET_KEY"])
    pv.accounts.set("cust_42", "4821")
    s = pv.sessions.create(user="cust_42", mode="shuffle")   # send s["session"], s["token"] to the browser
    pv.verify(s["session"])["result"]                        # "match" | "no_match" | "locked"
"""
from __future__ import annotations

import hashlib
import hmac
import json
import random
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Iterator, Mapping, Optional, Union

__all__ = [
    "PinVeil", "verify_webhook", "VERSION", "DEFAULT_API_BASE",
    "PinVeilError", "InvalidRequestError", "AuthenticationError", "NotFoundError", "LockedError",
    "RateLimitError", "PlanLimitError", "ApiError", "ConnectionError", "SignatureVerificationError",
]

VERSION = "0.2.0"
DEFAULT_API_BASE = "https://kalpalabs.dpdns.org/pinveil/api/v1"
_USER = re.compile(r"^[A-Za-z0-9._@-]{1,64}$")
_KEY = re.compile(r"^pv_secret_(test|live)_[A-Za-z0-9_-]{8,}$")
_SESSION = re.compile(r"^ses_[A-Za-z0-9_-]{8,64}$")
_MODES = ("shuffle", "shift", "veil")


class PinVeilError(Exception):
    """Base error. `code` is stable snake_case, `status` the HTTP status (0 if none)."""

    def __init__(self, message: str, code: str = "error", status: int = 0, retry_after_s: Optional[int] = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status = status
        self.retry_after_s = retry_after_s

    def __repr__(self) -> str:
        return f"{type(self).__name__}(code={self.code!r}, status={self.status}, message={self.message!r})"


class InvalidRequestError(PinVeilError): """400/409/413 and bad arguments (e.g. code weak_pin)."""
class AuthenticationError(PinVeilError): """401/403: wrong or revoked secret key."""
class PlanLimitError(PinVeilError): """402: the plan's monthly sessions are used up."""
class NotFoundError(PinVeilError): """404: unknown user, or a session not finished / already verified."""
class LockedError(PinVeilError): """423: too many wrong PINs; see retry_after_s."""
class RateLimitError(PinVeilError): """429."""
class ApiError(PinVeilError): """5xx or an unexpected answer."""
class ConnectionError(PinVeilError): """Network failure or timeout (no answer)."""  # noqa: A001
class SignatureVerificationError(PinVeilError): """A webhook signature didn't check out."""


def _error_for(status: int, body: Any) -> PinVeilError:
    e = body.get("error", {}) if isinstance(body, dict) and isinstance(body.get("error"), dict) else {}
    code = str(e.get("code") or f"http_{status}")
    msg = str(e.get("message") or f"PinVeil answered {status}.")
    ra = e.get("retry_after_s")
    ra = ra if isinstance(ra, int) else None
    cls = {401: AuthenticationError, 403: AuthenticationError, 402: PlanLimitError, 404: NotFoundError,
           423: LockedError, 429: RateLimitError}.get(status)
    if cls is None:
        cls = InvalidRequestError if 400 <= status < 500 else ApiError
    return cls(msg, code, status, ra)


def _bad(message: str, code: str = "invalid_argument") -> InvalidRequestError:
    return InvalidRequestError(message, code)


def _user(user: Any) -> str:
    if not isinstance(user, str) or not _USER.match(user):
        raise _bad("user must be 1-64 characters of A-Z a-z 0-9 . _ @ -", "bad_user")
    return user


class _Accounts:
    def __init__(self, c: "PinVeil"):
        self._c = c

    def set(self, user: str, pin: str) -> Dict[str, Any]:
        """Set or replace a user's PIN (4-8 digits, as a string). Weak PINs fail with code weak_pin."""
        _user(user)
        if not isinstance(pin, str) or not re.fullmatch(r"[0-9]{4,8}", pin):
            raise _bad("pin must be a string of 4-8 digits.", "bad_pin")
        return self._c._request("POST", "/accounts", {"user": user, "pin": pin}, idempotent=True)

    def delete(self, user: str) -> None:
        self._c._request("DELETE", "/accounts/" + urllib.parse.quote(_user(user), safe=""), idempotent=True)

    def unlock(self, user: str) -> Dict[str, Any]:
        return self._c._request("POST", "/accounts/" + urllib.parse.quote(_user(user), safe="") + "/unlock", idempotent=True)


class _Sessions:
    def __init__(self, c: "PinVeil"):
        self._c = c

    def create(self, user: str, mode: str = "shuffle", metadata: Optional[Mapping[str, str]] = None) -> Dict[str, Any]:
        """Start one PIN entry. Send only `session`, `token` (and `pair_url` for veil) to the browser."""
        _user(user)
        if mode not in _MODES:
            raise _bad("mode must be shuffle, shift or veil.", "bad_mode")
        body: Dict[str, Any] = {"user": user, "mode": mode}
        if metadata is not None:
            if not isinstance(metadata, Mapping) or len(metadata) > 10 or any(
                not isinstance(k, str) or not isinstance(v, str) or len(k) > 40 or len(v) > 500 for k, v in metadata.items()
            ):
                raise _bad("metadata: at most 10 string pairs.", "bad_metadata")
            body["metadata"] = dict(metadata)
        return self._c._request("POST", "/sessions", body)


class _Events:
    def __init__(self, c: "PinVeil"):
        self._c = c

    def list(self, limit: Optional[int] = None, starting_after: Optional[str] = None) -> Dict[str, Any]:
        q: Dict[str, str] = {}
        if limit is not None:
            q["limit"] = str(max(1, min(100, int(limit))))
        if starting_after:
            q["starting_after"] = str(starting_after)
        return self._c._request("GET", "/events" + ("?" + urllib.parse.urlencode(q) if q else ""), idempotent=True)

    def all(self, limit: int = 100) -> Iterator[Dict[str, Any]]:
        after = None
        while True:
            page = self.list(limit=limit, starting_after=after)
            data = page.get("data") or []
            yield from data
            if not page.get("has_more") or not data:
                return
            after = data[-1]["id"]


class _Webhooks:
    @staticmethod
    def verify(raw_body: Union[str, bytes], header: Optional[str], secret: str, tolerance: int = 300, now: Optional[int] = None) -> Dict[str, Any]:
        return verify_webhook(raw_body, header, secret, tolerance, now)


class PinVeil:
    """Client for the business-server routes. Create one per process and reuse it."""

    def __init__(self, secret_key: str, api_base: str = DEFAULT_API_BASE, timeout: float = 10.0, max_retries: int = 2):
        if not isinstance(secret_key, str) or not _KEY.match(secret_key):
            if isinstance(secret_key, str) and secret_key.startswith("pv_pub_"):
                raise _bad("That is a publishable key. Use the secret key (pv_secret_...) on your server.", "bad_key")
            raise _bad("Pass your secret key (pv_secret_test_... or pv_secret_live_...).", "bad_key")
        base = str(api_base or DEFAULT_API_BASE).rstrip("/")
        u = urllib.parse.urlsplit(base)
        local = u.hostname in ("localhost", "127.0.0.1", "::1")
        if not u.netloc or not (u.scheme == "https" or (local and u.scheme == "http")):
            raise _bad("api_base must use https (http only for localhost).", "bad_api_base")
        self.__key = secret_key
        self.api_base = base
        self.livemode = secret_key.startswith("pv_secret_live_")
        self.timeout = timeout
        self.max_retries = max_retries
        self.accounts = _Accounts(self)
        self.sessions = _Sessions(self)
        self.events = _Events(self)
        self.webhooks = _Webhooks()

    def __repr__(self) -> str:  # never show the key
        return f"PinVeil(api_base={self.api_base!r}, livemode={self.livemode})"

    def verify(self, session: str) -> Dict[str, Any]:
        """Read a finished session's result, once. Trust this, never the browser's done event."""
        if not isinstance(session, str) or not _SESSION.match(session):
            raise _bad("session must be the ses_... id from sessions.create.", "bad_session")
        # read-once: not repeated after a network failure (the first try may have consumed it)
        return self._request("POST", "/verify", {"session": session})

    def _request(self, method: str, path: str, body: Any = None, idempotent: bool = False) -> Any:
        data = None if body is None else json.dumps(body, separators=(",", ":")).encode("utf-8")
        if data is not None and len(data) > 2048:
            raise _bad("Request body is over 2 KB.", "too_large")
        headers = {"Authorization": "Bearer " + self.__key, "Accept": "application/json", "User-Agent": "pinveil-python/" + VERSION}
        if data is not None:
            headers["Content-Type"] = "application/json"
        attempt = 0
        while True:
            req = urllib.request.Request(self.api_base + path, data=data, method=method, headers=headers)
            try:
                with _OPENER.open(req, timeout=self.timeout) as res:  # noqa: S310 (scheme checked above)
                    status, text = res.status, res.read(1 << 20).decode("utf-8", "replace")
                    retry_after = res.headers.get("Retry-After")
            except urllib.error.HTTPError as e:
                status, text, retry_after = e.code, e.read(1 << 20).decode("utf-8", "replace"), e.headers.get("Retry-After")
            except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as e:
                if idempotent and attempt < self.max_retries:
                    time.sleep(_backoff(attempt)); attempt += 1; continue
                timed_out = isinstance(e, (socket.timeout, TimeoutError)) or "timed out" in str(e)
                raise ConnectionError("PinVeil did not answer in time." if timed_out else "Can't reach PinVeil.",
                                      "timeout" if timed_out else "network") from None
            parsed: Any = None
            if text:
                try:
                    parsed = json.loads(text)
                except ValueError:
                    parsed = None
            if 200 <= status < 300:
                if status != 204 and parsed is None:
                    raise ApiError("PinVeil sent an answer that isn't JSON.", "bad_response", status)
                return parsed
            if (status in (429, 503) or (idempotent and status >= 500)) and attempt < self.max_retries:
                try:
                    ra = float(retry_after) if retry_after else 0.0
                except ValueError:
                    ra = 0.0
                time.sleep(ra if 0 < ra <= 30 else _backoff(attempt)); attempt += 1; continue
            raise _error_for(status, parsed)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """urllib would follow a redirect and send the Authorization header with it, even to another host. Never follow one
    (pen test F10): a 3xx comes back as an error and the secret key goes nowhere else."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D102
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def _backoff(attempt: int) -> float:
    return min(4.0, 0.25 * 2 ** attempt) * (0.75 + random.random() * 0.5)


def verify_webhook(raw_body: Union[str, bytes], header: Optional[str], secret: str, tolerance: int = 300, now: Optional[int] = None) -> Dict[str, Any]:
    """Check the PinVeil-Signature header (t=<unix>,v1=<hex>) and return the parsed event.

    Pass the raw request body exactly as received. Constant-time compare; refuses signatures older than `tolerance` s.
    """
    def fail(m: str, code: str) -> SignatureVerificationError:
        return SignatureVerificationError(m, code)

    if not isinstance(secret, str) or not secret.startswith("pv_hook_"):
        raise fail("Pass your pv_hook_... webhook secret.", "bad_secret")
    if not isinstance(header, str) or not header or len(header) > 1024:
        raise fail("Missing PinVeil-Signature header.", "no_signature")
    if isinstance(raw_body, str):
        body = raw_body.encode("utf-8")
    elif isinstance(raw_body, (bytes, bytearray, memoryview)):
        body = bytes(raw_body)
    else:
        raise fail("raw_body must be the raw request body (str or bytes), not parsed JSON.", "bad_body")
    t_raw, sigs = None, []
    for part in header.split(","):
        k, sep, v = part.partition("=")
        if not sep:
            continue
        k, v = k.strip(), v.strip()
        if k == "t" and re.fullmatch(r"[0-9]{1,12}", v):
            t_raw = v
        elif k == "v1" and re.fullmatch(r"[0-9a-fA-F]{64}", v):
            sigs.append(v.lower())
    if t_raw is None or not sigs:
        raise fail("The PinVeil-Signature header is malformed.", "bad_signature_header")
    now = int(time.time()) if now is None else int(now)
    if not tolerance or tolerance <= 0 or abs(now - int(t_raw)) > tolerance:
        raise fail("The webhook is too old (or the clock is off).", "timestamp_out_of_range")
    expected = hmac.new(secret.encode("utf-8"), t_raw.encode("ascii") + b"." + body, hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(expected, s) for s in sigs):
        raise fail("The webhook signature doesn't match.", "signature_mismatch")
    try:
        return json.loads(body.decode("utf-8"))
    except ValueError:
        raise fail("The webhook body isn't JSON.", "bad_body") from None
