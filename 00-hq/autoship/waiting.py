"""Which waiting jobs of the free builder may be dropped (31 Dec 2026). On 26 Dec the size cap for research ideas also threw away
23 company tasks from the open-work list. Only research ideas expire now, and tasks dropped that way come back."""
TASK, FULL = "task", "queue full"


def expire_ideas(items, cap):
    ready = [i for i in items if i["status"] == "ready" and i.get("kind") != TASK]
    for old in ready[: max(0, len(ready) - cap)]:
        old["status"], old["why_status"] = "expired", FULL


def come_back(items):
    for i in items:
        if i.get("kind") == TASK and (i.get("status"), i.get("why_status")) == ("expired", FULL):
            i.update(status="ready", why_status="in scope")
