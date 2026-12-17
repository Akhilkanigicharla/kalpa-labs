# R-b5-security-20261218 · Weekly security + engineering review of 05-deals (from its eng-check)

_Agent: Guard · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-17T18:40:34Z · status: needs Akhil/Claude review_

**Weekly Security & Engineering Review – 05‑deals**  
*Reality‑checked. Default status = **NEEDS WORK** until proven otherwise.*

| # | Risk (one‑line) | Exact fix (what must be added) | Test that proves it |
|---|----------------|--------------------------------|----------------------|
| 1 | **Load‑balancing missing** – a single server can go down and take the whole deals site with it. | Deploy a load‑balancer (e.g., Cloudflare Load Balancing or AWS ELB) in front of all app instances; configure health‑checks and round‑robin routing. | Spin‑up two identical containers, kill one, and verify that HTTP 200 responses continue without interruption (automated script with curl ‑‑retry). |
| 2 | **Rate‑limiting absent** – attackers can hammer the API and exhaust resources. | Add middleware (e.g., `express-rate-limit`) that caps requests per IP to 60 req/min for public endpoints; store counters in Redis for distributed safety. | Run a load‑test that sends 100 requests in < 30 s from the same IP and assert the 61st response is 429 Too Many Requests. |
| 3 | **Input validation not enforced** – malformed data can lead to injection or crashes. | Introduce server‑side schema validation (e.g., Joi or Zod) for every incoming JSON payload; reject anything that fails the schema with 400. | Submit a deliberately malformed “deal” object (missing required `price` field) and confirm the API returns 400 and logs a validation error. |
| 4 | **Error handling only “manual”** – uncaught exceptions will leak stack traces or crash the process. | Implement a global error‑handler that catches all async errors, logs them (structured JSON, no secrets), and returns a generic 500 response with `Cache‑Control: no‑store`. | Trigger a known error (e.g., request a non‑existent route) and verify the response is 500 with no stack trace in the body, and that a log entry appears in `logs/error.log`. |
| 5 | **Backups listed as “manual”** – data loss risk if the database is corrupted. | Schedule automated daily snapshots of the production DB to an encrypted S3 bucket (or equivalent); retain at least 7 days and test restoration. | Run the backup script, then simulate a DB restore to a fresh instance and confirm all tables and rows match the source (checksum comparison). |

*All other “manual” items in the eng‑check (e.g., Caching, Monitoring, CI/CD) suffer the same evidence gap and should be treated as **NEEDS WORK** until concrete implementation and proof are supplied.*
