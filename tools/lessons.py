"""Load lessons and check them against the rules in LESSON_GUIDE.md."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GLYPHS = """columnar ciliated goblet squamous cuboidal luminal myoepithelial basal tumor pneumocyte1
pneumocyte2 tcell bcell plasma nk macrophage dendritic neutrophil mast fibroblast collagen vessel
adipocyte muscle nerve membrane cartilage antibody receptor dna
ducthyper ductatypia ductinsitu ductinvasive""".split()
WORDS_PER_MINUTE = 200
SECONDS_PER_CARD = 8
SECONDS_PER_QUESTION = 20


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def words(text):
    return len(re.findall(r"\S+", text))


def section_words(lesson):
    total = 0
    for section in lesson["sections"]:
        total += words(section["heading"])
        for block in section["body"]:
            total += sum(map(words, block["list"])) if isinstance(block, dict) else words(block)
    return total


def minutes(lesson):
    """Honest estimate of the whole lesson: reading, figure, cards and quiz."""
    read = section_words(lesson) + sum(map(words, lesson["on_your_slide"])) + words(lesson["key_idea"])
    read += sum(words(i["note"]) for i in lesson["figure"]["items"])
    read += sum(words(m["marks"]) + words(m["watch_out"]) for m in lesson["markers"])
    seconds = read / WORDS_PER_MINUTE * 60
    seconds += len(lesson["cards"]) * SECONDS_PER_CARD + len(lesson["quiz"]) * SECONDS_PER_QUESTION
    return max(1, round(seconds / 60))


def all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from all_strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from all_strings(v)


def check(lesson, filename, curriculum):
    """Return a list of problems; empty means the lesson is good to publish."""
    bad = []

    def need(ok, message):
        if not ok:
            bad.append(f"{filename}: {message}")

    fields = "number slug title dek module key_idea sections figure on_your_slide markers cards quiz read_more".split()
    missing = [f for f in fields if f not in lesson]
    if missing:
        return [f"{filename}: missing {', '.join(missing)}"]
    try:
        need(filename == f"{lesson['number']:03d}-{lesson['slug']}.json", "file name must be NNN-slug.json")
        need(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", lesson["slug"]), "slug must be lower case with hyphens")
        need(len(lesson["title"]) <= 60, "title over 60 characters")
        need(len(lesson["dek"]) <= 170, "dek over 170 characters")
        planned = {l["number"]: m["id"] for m in curriculum["modules"] for l in m["lessons"]}
        need(planned.get(lesson["number"]) == lesson["module"], "number and module must match curriculum.json")
        need(3 <= len(lesson["sections"]) <= 5, "needs 3 to 5 sections")
        count = section_words(lesson)
        need(450 <= count <= 950, f"sections have {count} words; aim for 550 to 900")
        need(5 <= minutes(lesson) <= 10, f"takes about {minutes(lesson)} minutes; must be 5 to 10")
        fig = lesson["figure"]
        limits = {"cast": (3, 8), "steps": (3, 6), "layers": (3, 6)}
        need(fig["type"] in limits, "figure type must be cast, steps or layers")
        low, high = limits.get(fig["type"], (0, 99))
        need(low <= len(fig["items"]) <= high, f"figure needs {low} to {high} items")
        for item in fig["items"]:
            need(item["glyph"] in GLYPHS, f"unknown glyph {item['glyph']}")
            need(words(item["note"]) <= 22, f"figure note too long: {item['name']}")
            need(len(item.get("markers", [])) <= 3, f"too many figure markers: {item['name']}")
        need(1 <= len(lesson["on_your_slide"]) <= 3, "on_your_slide needs 1 to 3 paragraphs")
        need(3 <= len(lesson["markers"]) <= 8, "needs 3 to 8 markers")
        for m in lesson["markers"]:
            need(all(m.get(k) for k in ("name", "gene", "marks", "watch_out")), "marker with an empty field")
        need(6 <= len(lesson["cards"]) <= 8, "needs 6 to 8 cards")
        for c in lesson["cards"]:
            need(c["q"] and words(c["a"]) <= 35, f"card answer missing or over 35 words: {c['q']}")
        need(len(lesson["quiz"]) == 5, "needs exactly 5 quiz questions")
        for q in lesson["quiz"]:
            need(len(q["options"]) == 4 and len(set(q["options"])) == 4, f"needs 4 different options: {q['q']}")
            need(isinstance(q["answer"], int) and 0 <= q["answer"] <= 3, f"answer must be 0 to 3: {q['q']}")
            need(bool(q["why"]), f"needs a why: {q['q']}")
        need(len({q["answer"] for q in lesson["quiz"]}) >= 3, "vary the position of the right answers")
        need(1 <= len(lesson["read_more"]) <= 3, "needs 1 to 3 books")
        for text in all_strings(lesson):
            need(not re.search(r"<[a-zA-Z/]|https?://|\]\(", text), f"no HTML or links: {text[:50]}")
            need(text.count("**") % 2 == 0, f"unclosed bold: {text[:50]}")
    except (KeyError, TypeError, IndexError) as error:
        bad.append(f"{filename}: wrong shape ({error!r})")
    return bad


def load(root=ROOT):
    """Return (config, curriculum, published lessons with dates, queued lessons, problems)."""
    root = Path(root)
    config, curriculum = read_json(root / "site.config.json"), read_json(root / "curriculum.json")
    dates = {p["number"]: p["date"] for p in read_json(root / "published.json")}
    problems, lessons = [], {}
    for path in sorted((root / "lessons").glob("*.json")):
        try:
            lesson = read_json(path)
        except ValueError as error:
            problems.append(f"{path.name}: not valid JSON ({error})")
            continue
        found = check(lesson, path.name, curriculum)
        problems += found
        if not found:
            if lesson["number"] in lessons:
                problems.append(f"{path.name}: duplicate lesson number")
            lessons[lesson["number"]] = lesson
    if sorted(dates) != list(range(1, len(dates) + 1)):
        problems.append("published.json: lessons must be published in order with no gaps")
    if list(dates.values()) != sorted(dates.values()):
        problems.append("published.json: dates must not go backwards")
    for number in dates:
        if number not in lessons:
            problems.append(f"published.json: lesson {number} has no valid file")
    published = [dict(lessons[n], date=dates[n]) for n in sorted(dates) if n in lessons]
    queued = [lessons[n] for n in sorted(lessons) if n not in dates]
    return config, curriculum, published, queued, problems
