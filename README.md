# Slide a Day

A public course in cancer biology: one 5 to 10 minute lesson every morning, with flashcards and a quiz.
It leans toward spatial biology, lung cancer and triple-negative breast cancer.

Subscribers all start at Lesson 1 and get one lesson a day in the same order, whenever they join.

Claude, an AI model, writes and reviews the lessons. No human expert has signed them off, and they are not
medical advice. If you spot a mistake, please open an issue.

## How it works

| File | What it is |
|---|---|
| `curriculum.json` | The planned lessons, in order |
| `lessons/` | One JSON file per lesson; `LESSON_GUIDE.md` has the rules |
| `published.json` | Which lessons are out, and when |
| `docs/` | The finished website, served by GitHub Pages. Built, so don't edit it by hand |
| `ROUTINE.md` | What the scheduled session does each morning |
| `EXPERT_CHECKS.md` | Claims a specialist should confirm |

Python 3 only, nothing to install:

```sh
python3 tools/check.py                         # check every lesson
python3 tools/publish.py --date 2026-12-25     # publish the next lesson and rebuild
python3 tools/build.py                         # rebuild only
python3 -m unittest discover tests
```

Subscriber addresses are kept in a private database, never here.
