#!/usr/bin/env python3
"""Check every lesson file. Exit 1 and list the problems if any."""
import sys
import lessons

_, _, published, queued, problems = lessons.load()
for lesson in published + queued:
    state = lesson.get("date", "queued")
    print(f"{lesson['number']:3d}  {state:10s}  {lessons.section_words(lesson)} words, "
          f"about {lessons.minutes(lesson)} min  {lesson['title']}")
print("\n".join(problems) if problems else "All lessons pass.")
sys.exit(bool(problems))
