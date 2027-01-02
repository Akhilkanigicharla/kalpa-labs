# R-b7-security-20270103 · Weekly security + engineering review of 07-trading (from its eng-check)

_Agent: Guard · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-02T18:53:45Z · status: waits for the free editor (closer.py)_

Many items in the engineering checklist are marked as manual and need to be addressed in future sprints.

| Row | Risk | Exact Fix | Test That Proves It |
| :--- | :--- | :--- | :--- |
| 2 | API abuse or DoS attacks | Add rate limits to all public endpoints | Send requests above the limit and verify a 429 response |
| 6 | Users accessing data they do not own | Check user ownership for every resource request | Try to access another user's data using a valid session |
| 7 | Unexpected data causing system crashes | Validate all input types and lengths | Send oversized or incorrectly typed payloads |
| 9 | Leaking system internals in error messages | Replace detailed stack traces with generic error messages in production | Trigger a 500 error and check the response body |
| 13 | Total data loss during a failure | Implement automated daily backups | Perform a full data restore from a backup file |
