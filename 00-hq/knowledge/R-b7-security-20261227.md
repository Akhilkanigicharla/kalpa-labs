# R-b7-security-20261227 · Weekly security + engineering review of 07-trading (from its eng-check)

_Agent: Guard · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-26T18:53:12Z · status: waits for the free editor (closer.py)_

Many items in the engineering checklist are marked manual and need to be addressed in future sprints.

| Row | Risk | Exact Fix | Test That Proves It |
| :--- | :--- | :--- | :--- |
| 2 | Server overload or brute force attacks | Add a rate limiter to API endpoints | Send **UNVERIFIED** 100 requests per minute and verify 429 status |
| 6 | Users accessing data or functions they should not | Check user permissions for every protected resource | Try to access a restricted endpoint with a low-privilege account |
| 7 | Unexpected input causing system crashes or logic errors | Validate all incoming data against a strict schema | Send a request with an incorrect data type to a required field |
| 9 | Leaking system internals through detailed error messages | Return generic error messages to the user and log details internally | Trigger a 500 error and check that no stack trace is visible |
| 13 | Permanent loss of trading data | Implement a scheduled backup system | Perform a full data restore from the latest backup |
