import copy
import json
import random
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build, lessons, mail, publish, subscribers  # noqa: E402

A, B, C = "a@example.org", "b@example.org", "c@example.org"


def person(email, next=1, last="", status="active", changed="2026-12-31T00:00:00+00:00", **more):
    return {"email": email, "status": status, "joined": "2026-12-31", "next": next, "last": last, "changed": changed, **more}


def listing(*rows, through="2026-12-31T12:00:00+00:00"):
    return {"through": through, "rows": list(rows)}


def morning(day):
    return (datetime(2027, 1, 1, 6, 35, tzinfo=ZoneInfo("America/New_York")) + timedelta(days=day - 1)).isoformat()


def run(state, day, latest, signups=(), stops=()):
    """A morning where everything works. Returns {email: lesson} and the new state."""
    p = subscribers.plan(state, {"signups": list(signups), "unsubscribes": list(stops)}, morning(day), latest)
    got = {e: g["lesson"] for g in p["groups"] for e in g["bcc"]}
    return got, subscribers.settle(p["state"], {g["ref"] for g in p["groups"]})["state"], p["notes"]


class Sequence(unittest.TestCase):
    def test_late_joiner_gets_the_same_lessons_in_the_same_order(self):
        state, seen = listing(person(A)), {A: [], B: []}
        for day in range(1, 21):
            got, state, _ = run(state, day, day, [["2027-01-08T20:00:00-05:00", B]])  # history is replayed daily
            for who, n in got.items(): seen[who].append(n)
        self.assertEqual(seen[A], list(range(1, 21)))
        self.assertEqual(seen[B], list(range(1, 13)))

    def test_never_ahead_of_the_site_or_twice_in_a_day(self):
        state = listing(person(A, 3, "2027-01-02"))
        self.assertEqual(run(state, 3, 2)[0], {})
        got, state, _ = run(state, 3, 3)
        self.assertEqual(got, {A: 3})
        later = subscribers.plan(state, {}, "2027-01-03T20:00:00-05:00", 9)
        self.assertEqual(later["groups"], [])

    def test_interrupted_run_stops_until_recovered(self):
        p = subscribers.plan(listing(person(A, 5), person(B, 2)), {}, morning(5), 9)
        with self.assertRaises(subscribers.Stop) as stop:
            subscribers.plan(p["state"], {}, morning(6), 9)
        went = next(g["ref"] for g in p["groups"] if g["lesson"] == 5)
        self.assertIn(went, str(stop.exception))
        state = subscribers.settle(p["state"], {went}, clear=True)["state"]
        self.assertEqual(run(state, 6, 9)[0], {A: 6, B: 2})

    def test_months_of_messy_mornings_never_skip_or_repeat(self):
        rng = random.Random(4)
        people = [f"p{i}@example.org" for i in range(130)]
        joins = [[(datetime.fromisoformat(morning(rng.randint(1, 60))) - timedelta(hours=rng.randint(1, 20))).isoformat(), e] for e in people]
        state, inbox, latest = listing(person(A)), {e: [] for e in people + [A]}, 0
        for day in range(1, 121):
            latest += rng.random() > .05       # some days no lesson goes out
            if rng.random() < .08: continue    # some days nothing runs
            p = subscribers.plan(state, {"signups": joins}, morning(day), latest)
            state, sent, crashed = p["state"], set(), rng.random() < .15
            for g in p["groups"]:
                if rng.random() < .1: continue  # this send failed
                for e in g["bcc"]: inbox[e].append(g["lesson"])
                sent.add(g["ref"])
                if crashed: break               # died before saving
                state = subscribers.settle(state, {g["ref"]})["state"]
            left = {r.get("pending") for r in state["rows"]} - {None}
            state = subscribers.settle(state, sent & left, clear=True)["state"]
        for e, got in inbox.items():
            self.assertEqual(got, list(range(1, len(got) + 1)), e)
            self.assertGreater(len(got), 20)

    def test_unsubscribe_and_rejoin_follow_the_clock(self):
        state = listing(person(A), person(B, 4, "2027-01-03"))
        stop = [["2027-01-04T09:00:00-05:00", B]]
        got, state, _ = run(state, 5, 9, [], stop)
        self.assertNotIn(B, got)
        got, state, _ = run(state, 6, 9, [["2026-12-20T09:00:00-05:00", B]], stop)  # the old sign-up doesn't revive it
        self.assertNotIn(B, got)
        got, state, _ = run(state, 7, 9, [["2027-01-06T18:00:00-05:00", B]], [["2027-01-06T17:00:00-05:00", B]])
        self.assertEqual(got[B], 4)

    def test_unsubscribe_from_an_unknown_address_is_reported(self):
        notes = run(listing(person(A)), 2, 2, [], [["2027-01-01T18:00:00-05:00", C]])[2]
        self.assertTrue(any("ASK THE OWNER" in n for n in notes))

    def test_damaged_or_empty_lists_stop_the_run(self):
        for bad in (listing(), listing(person(A), person(A)), listing(person(A, "3")), listing(person("no")), listing(person(A), through="")):
            with self.assertRaises(subscribers.Stop):
                subscribers.plan(bad, {}, morning(2), 3)

    def test_odd_addresses_are_ignored(self):
        odd = ["x", "a..b@example.org", ".a@example.org", "a@-x-.com", "x@example.org, y@example.org", "x@example.org\nBcc: y@example.org"]
        got, state, notes = run(listing(person(A)), 2, 1, [["2027-01-01T18:00:00-05:00", o] for o in odd] + [["2027-01-01T18:00:00-05:00", " B@Example.org "]])
        self.assertEqual(got, {A: 1, B: 1})
        self.assertTrue(any("unusable" in n for n in notes))

    def test_flood_is_held_and_readers_go_first(self):
        bots = [["2027-01-01T18:00:00-05:00", f"bot{i}@example.org"] for i in range(300)]
        got, state, notes = run(listing(person(A, 2)), 2, 2, bots)
        self.assertEqual(got, {A: 2})
        self.assertEqual(sum(r["status"] == "held" for r in state["rows"]), 300)
        p = subscribers.plan(listing(*[person(f"n{i}@example.org") for i in range(900)], person(A, 30)), {}, morning(2), 40)
        self.assertEqual(p["groups"][0]["bcc"], [A])
        self.assertEqual(sum(len(g["bcc"]) for g in p["groups"]), subscribers.PER_DAY)
        self.assertLessEqual(max(len(g["bcc"]) for g in p["groups"]), 80)

    def test_one_bad_address_only_delays_the_others(self):
        people = [f"p{i}@example.org" for i in range(60)]
        state, reached = listing(*[person(e) for e in people]), set()
        for day in range(1, 7):
            p = subscribers.plan(state, {}, morning(day), 1)
            refused = {g["ref"] for g in p["groups"] if people[7] in g["bcc"]}
            state = subscribers.settle(p["state"], {g["ref"] for g in p["groups"]} - refused, refused)["state"]
        by = {r["email"]: r for r in state["rows"]}
        self.assertEqual(by[people[7]]["status"], "invalid")
        self.assertTrue(all(by[e]["next"] == 2 for e in people if e != people[7]))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.ids.add(attrs.get("id"))
        for key in ("href", "src"):
            if key in attrs: self.links.append(attrs[key])


class Site(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        for name in ("curriculum.json", "site.config.json", "published.json"):
            shutil.copy(ROOT / name, self.dir / name)
        shutil.copytree(ROOT / "lessons", self.dir / "lessons")

    def test_every_lesson_file_passes(self):
        self.assertEqual(lessons.load(ROOT)[4], [])

    def test_publish_adds_one_lesson_a_day_and_keeps_old_pages(self):
        (self.dir / "published.json").write_text('[{"number":1,"date":"2027-01-01"}]')
        out = self.dir / "docs"
        if not (list((self.dir / "lessons").glob("002-*.json"))): self.skipTest("lesson 2 not written yet")
        self.assertEqual(publish.publish("2027-01-02", self.dir, out), 2)
        self.assertIsNone(publish.publish("2027-01-02", self.dir, out))
        self.assertEqual(len(list(out.glob("lessons/*/index.html"))), 2)

    def test_queued_lessons_are_not_on_the_site_and_links_resolve(self):
        numbers = [int(p.name[:3]) for p in sorted((self.dir / "lessons").glob("*.json"))]
        (self.dir / "published.json").write_text(json.dumps([{"number": n, "date": "2027-01-01"} for n in numbers]))
        out = self.dir / "docs"
        build.build(self.dir, out)
        for file in out.rglob("*.html"):
            parser = Links()
            parser.feed(file.read_text(encoding="utf-8"))
            for link in parser.links:
                if link.startswith(("http", "data:", "mailto:")): continue
                path, _, anchor = link.partition("#")
                target = (file.parent / path).resolve() if path else file
                self.assertTrue(target.exists(), f"{file}: {link}")
                if anchor and target != file:
                    self.assertIn(f'id="{anchor}"', target.read_text(encoding="utf-8"))
        (self.dir / "published.json").write_text('[{"number":1,"date":"2027-01-01"}]')
        build.build(self.dir, out)
        self.assertEqual(len(list(out.glob("lessons/*"))), 1)

    def test_checker_catches_broken_lessons(self):
        curriculum = lessons.read_json(ROOT / "curriculum.json")
        file = "001-four-tissues.json"
        good = lessons.read_json(ROOT / "lessons" / file)
        self.assertEqual(lessons.check(good, file, curriculum), [])
        for change in ({"quiz": good["quiz"][:4]}, {"dek": "<b>x</b>"}, {"module": "lung"}, {"sections": good["sections"][:1]}, {"cards": "x"}):
            self.assertTrue(lessons.check({**copy.deepcopy(good), **change}, file, curriculum), change)

    def test_text_is_escaped(self):
        self.assertEqual(build.rich('a <b> & **bold** *it*'), "a &lt;b&gt; &amp; <strong>bold</strong> <em>it</em>")
        self.assertNotIn("</script", build.script_json({"x": "</script>"}))

    def test_email_is_complete_and_small_enough_for_gmail(self):
        message = mail.make(1, "20270101-L1-1", ROOT)
        self.assertIn("unsubscribe", message["html"])
        self.assertIn("Answers", message["html"])
        self.assertIn("20270101-L1-1", message["html"])
        self.assertLess(len(message["html"].encode()), 100_000)

    def test_signup_links_hold_the_whole_message(self):
        html = build.signup({"name": "Slide a Day", "signup": {"open": True, "email_address": "owner@example.org"}})
        self.assertIn("mailto:owner@example.org?subject=Subscribe%20to%20Slide%20a%20Day&amp;body=", html)
        self.assertIn("to=owner%40example.org", html)
        self.assertNotIn("href", build.signup({"name": "x", "signup": {"open": False, "email_address": "owner@example.org"}}))

    def test_no_subscriber_address_in_the_repo(self):
        for name in ("site.config.json", "curriculum.json", "published.json"):
            text = (ROOT / name).read_text()
            if name != "site.config.json": self.assertNotIn("@", text)


if __name__ == "__main__":
    unittest.main()
