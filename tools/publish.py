#!/usr/bin/env python3
"""Publish the next lesson for a given day, then rebuild the site.

    python3 tools/publish.py --date 2026-12-25

Safe to run twice: if a lesson already went out that day (or later), nothing new is published.
"""
import argparse
import json
from datetime import date
from pathlib import Path

import build
import lessons


def publish(day, root=lessons.ROOT, out=None):
    date.fromisoformat(day)
    root = Path(root)
    _, _, published, queued, problems = lessons.load(root)
    if problems:
        raise SystemExit("Nothing published. Fix these first:\n" + "\n".join(problems))
    if published and published[-1]["date"] >= day:
        build.build(root, out)
        return None
    wanted = len(published) + 1
    if not queued or queued[0]["number"] != wanted:
        raise SystemExit(f"Nothing published: lesson {wanted} has not been written yet")
    record = [{"number": l["number"], "date": l["date"]} for l in published] + [{"number": wanted, "date": day}]
    (root / "published.json").write_text("[\n" + ",\n".join("  " + json.dumps(r) for r in record) + "\n]\n")
    build.build(root, out)
    return wanted


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True, help="today in New York, YYYY-MM-DD")
    number = publish(parser.parse_args().date)
    print(f"Published lesson {number}" if number else "A lesson already went out for this date; site rebuilt")
