#!/usr/bin/env python3
"""Decide who gets which lesson. Everyone starts at Lesson 1 and moves one lesson per day.

    subscribers.py plan    STATE EVENTS --now 2026-12-25T06:35:00-05:00 --latest 2
    subscribers.py after   STATE [--sent REF,REF] [--refused REF,REF]
    subscribers.py recover STATE [--sent REF,REF]

STATE is the saved list, a JSON object {"through": time, "rows": [{email, status, joined, next, last, ...}]}.
EVENTS is {"signups": [[time, email], ...], "unsubscribes": [[time, email], ...]}; times carry a UTC offset.
Both hold email addresses, so keep them outside this public repository.

Every command prints {"state": ..., "groups": [...], "notes": [...]}. Save the new state before doing anything else.

`plan` marks each person as pending under a reference BEFORE anything is sent. `after` moves on the people whose
message went out. If a run dies in between, the next `plan` refuses to continue until `recover` has been told
which references really were sent, so nobody gets a lesson twice and nobody misses one.
"""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
EMAIL = re.compile(rf"(?=.{{1,64}}@)[a-z0-9_%+'-]+(?:\.[a-z0-9_%+'-]+)*@(?:{LABEL}\.)+[a-z]{{2,24}}")
BATCHES = [80, 20, 5, 1]  # a refused group is split smaller each day until the bad address stands alone
NEW_PER_RUN = 100         # more than this at once is held for the owner to look at
PER_DAY = 400             # stay under Gmail's daily recipient limit
STATUSES = {"active", "unsubscribed", "held", "invalid"}


class Stop(Exception):
    """Something needs a decision before any email goes out."""


def moment(value):
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(timezone.utc) if parsed.tzinfo else None


def clean(value):
    email = str(value).strip().lower()
    return email if EMAIL.fullmatch(email) else None


def check(state):
    """Refuse to guess about a damaged list."""
    rows, seen = state.get("rows"), set()
    if not rows:
        raise Stop("The subscriber list is empty. The owner should always be on it, so something went wrong.")
    if not moment(state.get("through")):
        raise Stop("The list has no valid 'through' time.")
    for r in rows:
        ok = (clean(r.get("email")) == r.get("email") and r["email"] not in seen and r.get("status") in STATUSES
              and isinstance(r.get("next"), int) and r["next"] >= 1 and moment(r.get("changed"))
              and (r.get("last") == "" or re.fullmatch(r"\d{4}-\d\d-\d\d", str(r.get("last")))))
        if not ok:
            raise Stop(f"Row for {r.get('email')!r} is damaged or repeated. Fix it before sending.")
        seen.add(r["email"])


def plan(state, events, now, latest):
    check(state)
    if any(r.get("pending") for r in state["rows"]):
        refs = sorted({r["pending"] for r in state["rows"] if r.get("pending")})
        raise Stop("The last run stopped partway. Look for these references in Gmail Sent, then run recover: " + ", ".join(refs))
    start, through = moment(now), moment(state["through"])
    if not start or start < through:
        raise Stop("--now must carry a UTC offset and be later than the last run")
    today = start.astimezone(ZoneInfo("America/New_York")).date().isoformat()
    rows = {r["email"]: dict(r) for r in state["rows"]}
    count, fresh = Counter(), []

    happened = []
    for kind in ("signups", "unsubscribes"):
        for when, raw in events.get(kind, []):
            when, email = moment(when), clean(raw)
            if not when or not email:
                count["unusable"] += 1
            elif through < when <= start:  # older ones were handled by an earlier run
                happened.append((when, kind, email))
    for when, kind, email in sorted(happened):
        r, stamp = rows.get(email), when.isoformat()
        if kind == "signups" and r is None:
            rows[email] = {"email": email, "status": "active", "joined": today, "next": 1, "last": "", "changed": stamp}
            fresh.append(email)
        elif kind == "signups" and r["status"] == "unsubscribed":
            r.update(status="active", changed=stamp)  # picks up where they stopped
            count["returned"] += 1
        elif kind == "unsubscribes" and r is None:
            count["unmatched"] += 1
        elif kind == "unsubscribes" and r["status"] in ("active", "held"):
            r.update(status="unsubscribed", changed=stamp)
            count["left"] += 1
    if len(fresh) > NEW_PER_RUN:
        for email in fresh:
            if rows[email]["status"] == "active":
                rows[email]["status"] = "held"

    due = [r for r in rows.values() if r["status"] == "active" and r["next"] <= latest and r["last"] < today]
    due.sort(key=lambda r: -r["next"])  # long-time readers first if the daily limit bites
    waiting, due = due[PER_DAY:], due[:PER_DAY]
    piles = {}
    for r in due:
        piles.setdefault((r["next"], r.get("refusals", 0)), []).append(r)
    groups = []
    for (lesson, refusals), people in piles.items():
        size = BATCHES[min(refusals, len(BATCHES) - 1)]
        for i in range(0, len(people), size):
            ref = f"{today.replace('-', '')}-L{lesson}-{len(groups) + 1}"
            for r in people[i:i + size]:
                r["pending"] = ref
            groups.append({"ref": ref, "lesson": lesson, "bcc": [r["email"] for r in people[i:i + size]]})

    notes = [f"New: {len(fresh)}. Returned: {count['returned']}. Unsubscribed: {count['left']}. To email today: {len(due)}."]
    if len(fresh) > NEW_PER_RUN:
        notes.append(f"ASK THE OWNER: {len(fresh)} sign-ups at once looks like a bot. They are held, not emailed.")
    if count["unmatched"]:
        notes.append(f"ASK THE OWNER: {count['unmatched']} people asked to stop from an address that is not on the list.")
    if waiting:
        notes.append(f"{len(waiting)} people wait until tomorrow because of the daily limit.")
    if count["unusable"]:
        notes.append(f"{count['unusable']} sign-up or stop requests had an unusable address or time.")
    return {"state": {"through": start.isoformat(), "day": today, "rows": list(rows.values())}, "groups": groups, "notes": notes}


def settle(state, sent=(), refused=(), clear=False):
    """Move on everyone in the sent groups. With clear, everyone still pending simply gets the lesson next time."""
    check(state)
    known = {r.get("pending") for r in state["rows"]} - {None}
    unknown = (set(sent) | set(refused)) - known
    if unknown:
        raise Stop("Not pending: " + ", ".join(sorted(unknown)))
    rows, notes = [], []
    for r in map(dict, state["rows"]):
        ref = r.get("pending")
        if ref and (ref in sent or ref in refused or clear):
            del r["pending"]
            if ref in sent:
                day = f"{ref[:4]}-{ref[4:6]}-{ref[6:8]}"
                r.update(next=r["next"] + 1, last=day)
                r.pop("refusals", None)
            elif ref in refused:
                r["refusals"] = r.get("refusals", 0) + 1
                if r["refusals"] >= len(BATCHES):
                    r["status"] = "invalid"
                    notes.append("One address was refused on its own and is now marked invalid.")
        rows.append(r)
    return {"state": {**state, "rows": rows}, "groups": [], "notes": notes}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["plan", "after", "recover"])
    parser.add_argument("state")
    parser.add_argument("events", nargs="?")
    parser.add_argument("--now")
    parser.add_argument("--latest", type=int, help="highest lesson that is live on the site")
    parser.add_argument("--sent", default="")
    parser.add_argument("--refused", default="")
    a = parser.parse_args()
    read = lambda path: json.loads(open(path, encoding="utf-8").read())
    refs = lambda text: {x.strip() for x in text.split(",") if x.strip()}
    if a.step == "plan" and not (a.events and a.now and a.latest is not None):
        parser.error("plan needs EVENTS, --now and --latest")
    try:
        if a.step == "plan":
            result = plan(read(a.state), read(a.events), a.now, a.latest)
        else:
            result = settle(read(a.state), refs(a.sent), refs(a.refused), clear=a.step == "recover")
    except Stop as reason:
        sys.exit(f"STOP: {reason}")
    json.dump(result, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
