# R-b6-security-20270102 · Weekly security + engineering review of 06-finops (from its eng-check)

_Agent: Guard · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-01T20:57:19Z · status: waits for the free editor (closer.py)_

| Row | Risk | Fix | Test |
|---|---|---|---|
| 2 | API abuse or DoS attacks | Add rate limiting at the API gateway or middleware | Send 50 requests in 1 second and verify a 429 status |
| 6 | IDOR or unauthorized data access | Verify resource ownership in every database query | Attempt to read a record using another user's ID |
| 7 | System crashes from malformed data | Use Pydantic for all request schema validation | Send a string in a numeric field and verify rejection |
| 9 | Information leakage via stack traces | Implement a global exception handler for generic errors | Trigger a 500 error and check that no paths are leaked |
| 13 | Permanent data loss | Enable automated daily database backups | Restore a backup to a staging instance and verify data |
