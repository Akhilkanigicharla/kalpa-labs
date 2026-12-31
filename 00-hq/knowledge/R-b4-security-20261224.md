# R-b4-security-20261224 · Weekly security + engineering review of 04-extensions (from its eng-check)

_Agent: Guard · model gemini-3.6-flash · Vigil: PASS (qwen/qwen3.8-27b, accuracy 4/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-25T08:16:04Z · status: waits for the free editor (closer.py)_

Status: NEEDS WORK

1. Row: Automatic Check (Timeouts).  
   Risk: **UNVERIFIED** Hanging Drive calls freeze background execution if fetch timeouts are omitted.  
   Severity: Medium.  
   Fix: Add `AbortSignal.timeout` explicitly to server fetch calls in the Drive integration logic.  
   Verdict: hold — Gate evidence: eng-check.md shows PASS for Timeouts checks ("0 server file(s) checked per call"), but manual implementation verification is needed.  
   Test: Assert background fetch calls fail gracefully when network requests exceed timeout limits.

2. Row: 5 (Authentication).  
   Risk: **UNVERIFIED** Flaws in offline signature verification could allow unauthorized Pro license activation.  
   Severity: High.  
   Fix: Ensure rigid signature validation and boundary checking on ECDSA public key verification.  
   Verdict: go — Gate evidence: eng-check.md lists Authentication as "done: Pro needs a licence key signed by Kalpa Labs (ECDSA P-256), checked offline".  
   Test: Pass tampered license keys to confirm offline validation rejects invalid signatures.

3. Row: Missing (CSP / Content Security Policy).  
   Risk: **UNVERIFIED** Missing or broad Content Security Policy permits dynamic script execution or inline script injection.  
   Severity: High.  
   Fix: Enforce a strict manifest Content Security Policy disallowing unpinned remote scripts and unsafe dynamic execution (`eval`).  
   Verdict: hold — Gate evidence: eng-check.md notes automated security tests for permissions and code evaluation, but manifest CSP configuration requires explicit verification.  
   Test: Run manifest parser checks to confirm no dynamic script policies or broad remote sources are permitted.

4. Row: Missing (Security Headers / Framing).  
   Risk: **UNVERIFIED** Extension popup and options pages could be embedded improperly if web-accessible bounds are misconfigured.  
   Severity: Low.  
   Fix: Restrict extension web-accessible resources and prevent external framing of internal extension pages.  
   Verdict: hold — Gate evidence: eng-check.md checks security rules, but web-accessible scope must be strictly restricted.  
   Test: Validate extension manifest to confirm options and popup pages are not exposed as web-accessible resources.
