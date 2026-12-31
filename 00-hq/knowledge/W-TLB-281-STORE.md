# W-TLB-281-STORE · Tab Lifeboat 2.8.1 to the Chrome store (waits on Sir's yes)

_Agent: Kavi · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-31T10:32:56Z · status: waits for the free editor (closer.py)_

Tab Lifeboat 2.8.1 Deployment Steps

1. Wait for approval from Akhil.
2. Merge PR 405, finalize the Pro decision, then merge PR 412.
3. Run tab-lifeboat-store.yml in publish mode on the main branch.
4. Update the Chrome Dashboard with the description, privacy URL, and Location box.
5. Verify the update by reading the public store page.

Privacy Notice Requirements
The privacy URL must clearly state:
- Purpose of data handling.
- Data retention period.
- Route for data deletion.
- Contact point for requests.

Note: The API only sends the zip file. All other dashboard changes are manual.
