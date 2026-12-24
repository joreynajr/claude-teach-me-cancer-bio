#!/usr/bin/env python3
"""Build the website into docs/ from lessons/, curriculum.json and published.json."""
import json
import re
import shutil
import sys
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote, urlencode

import lessons
import scene
from glyphs import GLYPHS

ROOT = lessons.ROOT
RECALL_GAPS = (1, 3, 7, 14, 30)  # bring back a card from this many lessons ago
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' r='15' "
           "fill='%23f3a9c5'/%3E%3Ccircle cx='17' cy='17' r='8' fill='%2341277f'/%3E%3C/svg%3E")


def rich(text):
    """Escape, then allow **bold** and *italic*."""
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"(?<!\*)\*([^*\s][^*]*?)\*(?!\*)", r"<em>\1</em>", text)


def nice_date(iso):
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def script_json(data):
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def folder(lesson):
    return f"lessons/{lesson['number']:03d}-{lesson['slug']}/"


def recall(lesson, published):
    """Cards from earlier lessons, at growing gaps. Same picks every build."""
    by_number = {l["number"]: l for l in published}
    picks = []
    for gap in RECALL_GAPS:
        old = by_number.get(lesson["number"] - gap)
        if old:
            i = (lesson["number"] + gap) % len(old["cards"])
            picks.append({"lesson": old, "card": old["cards"][i]})
    return picks


def signup(config):
    """Readers join by sending an email. That proves the address is theirs, so nobody can sign up someone else."""
    s = config["signup"]
    if not (s["open"] and s["email_address"]):
        return '<p class="soon"><strong>Email sign-up opens soon.</strong> Until then, every lesson is here to read in order.</p>'
    to, subject, message = s["email_address"], f"Subscribe to {config['name']}", "Please send me the daily lessons."
    q = lambda **k: escape(urlencode(k, quote_via=quote))
    ways = [("Gmail", "https://mail.google.com/mail/?" + q(view="cm", fs="1", to=to, su=subject, body=message)),
            ("Outlook", "https://outlook.office.com/mail/deeplink/compose?" + q(to=to, subject=subject, body=message)),
            ("My mail app", f"mailto:{escape(to)}?" + q(subject=subject, body=message))]
    return ('<p>Pick your mail. The message is already written, so just press send.</p><p class="cta">'
            + "".join(f'<a class="button" href="{url}">{name}</a>' for name, url in ways)
            + f'</p><p>Or email <strong>{escape(to)}</strong> with the subject “{escape(subject)}”.</p>')


def signup_band(config):
    return (f'<section class="band signup" id="signup"><div class="wrap two"><div><h2>Get it by email, from Lesson 1</h2>'
            f'<p>Everyone starts at the beginning. Whatever day you join, you get Lesson 1 first, then one lesson each morning '
            f'in the same order.</p></div><div>{signup(config)}<p class="small">Your address is only used to send the lessons, and is never '
            f'shown on this site. Reply “unsubscribe” to any lesson to stop.</p></div></div></section>')


def page(config, title, description, body, depth=0, path="", data=None):
    up = "../" * depth
    full = config["name"] if title == config["name"] else f"{title} | {config['name']}"
    extra = f'<script type="application/json" id="data">{script_json(data)}</script>' if data is not None else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{escape(full)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{escape(description)}">
<meta property="og:title" content="{escape(full)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{escape(config['site_url'] + path)}">
<link rel="icon" href="{FAVICON}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Gabarito:wght@500;700&amp;family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,650;1,7..72,400&amp;display=swap">
<link rel="stylesheet" href="{up}style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><a class="brand" href="{up}index.html">{escape(config['name'])}</a>
<nav aria-label="Main"><a href="{up}index.html#lessons">Lessons</a><a href="{up}review/index.html">Flashcards</a><a href="{up}markers/index.html">Markers</a><a href="#signup">Sign up</a></nav></div></header>
<main id="main">
{body}
{signup_band(config)}
</main>
<footer><div class="wrap"><p>One person learning cancer biology in public. Claude, an AI model, writes the lessons from textbook-level knowledge and
checks them before they go out, but no human expert reviews them, so check anything important in a textbook. This is not medical advice.</p>
<p><a href="{escape(config['repo_url'])}/issues">Report a mistake</a></p></div></footer>
{extra}
<script src="{up}app.js"></script>
</body>
</html>
"""


def figure(fig):
    items = []
    for item in fig["items"]:
        tags = "".join(f"<code>{escape(m)}</code>" for m in item.get("markers", []))
        art = GLYPHS[item["glyph"]]
        if fig["type"] == "layers":
            art = f'<div class="tile" aria-hidden="true">{art * 9}</div>'
        items.append(f'<li>{art}<div><h3>{escape(item["name"])}</h3><p>{rich(item["note"])}</p>'
                     f'{f"<p class=tags>{tags}</p>" if tags else ""}</div></li>')
    tag = "ul" if fig["type"] == "cast" else "ol"
    return (f'<figure class="fig {fig["type"]}"><figcaption>{escape(fig["title"])}</figcaption>'
            f'<{tag}>{"".join(items)}</{tag}></figure>')


def card_list(cards):
    return "".join(f'<details class="qa"><summary>{rich(c["q"])}</summary><p>{rich(c["a"])}</p></details>' for c in cards)


def lesson_page(config, module, lesson, published, upcoming):
    text = ""
    for i, section in enumerate(lesson["sections"]):
        text += f'<h2>{escape(section["heading"])}</h2>'
        for block in section["body"]:
            if isinstance(block, dict):
                text += "<ul>" + "".join(f"<li>{rich(x)}</li>" for x in block["list"]) + "</ul>"
            else:
                text += f"<p>{rich(block)}</p>"
        if i == 1 or len(lesson["sections"]) == 1:
            text += figure(lesson["figure"])
    rows = "".join(f'<div class="marker"><h3>{escape(m["name"])} <code>{escape(m["gene"])}</code></h3><p>{rich(m["marks"])}</p>'
                   f'<p class="watch"><strong>Watch out:</strong> {rich(m["watch_out"])}</p></div>' for m in lesson["markers"])
    quiz = ""
    for i, q in enumerate(lesson["quiz"]):
        options = "".join(f'<button type="button" data-o="{j}">{rich(o)}</button>' for j, o in enumerate(q["options"]))
        quiz += (f'<li class="question" data-q="{i}"><p>{rich(q["q"])}</p><div class="options">{options}</div>'
                 f'<p class="why" role="status"></p></li>')
    key = "".join(f'<li>{rich(q["options"][q["answer"]])}. {rich(q["why"])}</li>' for q in lesson["quiz"])
    old = recall(lesson, published)
    again = ""
    if old:
        again = ('<section class="wrap read"><h2>From earlier lessons</h2><p>Answer in your head, then open to check.</p>'
                 + "".join(f'<details class="qa"><summary>{rich(o["card"]["q"])}</summary><p>{rich(o["card"]["a"])} '
                           f'<a href="../../{folder(o["lesson"])}index.html">Lesson {o["lesson"]["number"]}</a></p></details>' for o in old)
                 + "</section>")
    near = {l["number"]: l for l in published}
    prev, nxt = near.get(lesson["number"] - 1), near.get(lesson["number"] + 1)
    turn = f'<a href="../../{folder(prev)}index.html"><span>Previous</span>{escape(prev["title"])}</a>' if prev else "<span></span>"
    if nxt:
        turn += f'<a href="../../{folder(nxt)}index.html"><span>Next</span>{escape(nxt["title"])}</a>'
    elif upcoming:
        turn += f'<div><span>Tomorrow</span>{escape(upcoming)}</div>'
    books = "".join(f'<li><em>{escape(b["book"])}</em>: {escape(b["topic"])}</li>' for b in lesson["read_more"])
    body = f"""<article>
<header class="band lead"><div class="wrap"><p class="meta">Lesson {lesson['number']} · {escape(module['title'])} · {lessons.minutes(lesson)} minutes</p>
<h1>{escape(lesson['title'])}</h1><p class="dek">{rich(lesson['dek'])}</p></div></header>
<div class="wrap read"><p class="key"><strong>If you remember one thing:</strong> {rich(lesson['key_idea'])}</p>{text}</div>
<section class="band slide"><div class="wrap read"><h2>On your slide</h2>{"".join(f"<p>{rich(p)}</p>" for p in lesson['on_your_slide'])}</div></section>
<section class="wrap wide"><h2>Markers to know</h2><div class="markers">{rows}</div></section>
<section class="band practice" id="flashcards"><div class="wrap read"><h2>Flashcards</h2><div id="deck">{card_list(lesson['cards'])}</div></div></section>
<section class="wrap read" id="quiz"><h2>Quiz</h2><ol class="quiz">{quiz}</ol><p id="score" role="status"></p><noscript><h3>Answers</h3><ol>{key}</ol></noscript></section>
{again}
<section class="wrap read small"><h2>Read more</h2><ul>{books}</ul><p>Published {nice_date(lesson['date'])}</p></section>
<nav class="wrap read turn" aria-label="Lessons">{turn}</nav>
</article>"""
    data = {"kind": "lesson", "number": lesson["number"], "cards": lesson["cards"],
            "quiz": [{"answer": q["answer"], "why": q["why"]} for q in lesson["quiz"]]}
    return page(config, lesson["title"], lesson["dek"], body, 2, folder(lesson), data)


def home(config, curriculum, published):
    done = {l["number"]: l for l in published}
    latest = published[-1]
    total = sum(len(m["lessons"]) for m in curriculum["modules"])
    chips, info = "", []
    for i, (kind, label, marker, line, number) in enumerate(scene.CAST):
        chips += f'<button type="button" data-kind="{kind}" aria-pressed="false"><i class="dot {kind}"></i>{label}</button>'
        info.append({"kind": kind, "label": label, "marker": marker, "line": line, "lesson": number,
                     "url": folder(done[number]) + "index.html" if number in done else None})
    modules = ""
    for m in curriculum["modules"]:
        rows, live = "", 0
        for l in m["lessons"]:
            p = done.get(l["number"])
            if p:
                live += 1
                rows += (f'<li data-lesson="{p["number"]}"><b>{p["number"]}</b><a href="{folder(p)}index.html">{escape(p["title"])}</a>'
                         f'<span>{nice_date(p["date"])}</span></li>')
            else:
                rows += f'<li class="later"><b>{l["number"]}</b>{escape(l["title"])}</li>'
        state = f"{live} of {len(m['lessons'])} published" if live else f"{len(m['lessons'])} lessons to come"
        modules += (f'<details class="module"{" open" if live else ""}><summary><h3>{escape(m["title"])}</h3><p>{escape(m["blurb"])}</p>'
                    f'<span>{state}</span></summary><ol>{rows}</ol></details>')
    body = f"""<section class="band lead home"><div class="wrap two"><div><h1>I’m learning cancer biology, one slide a day</h1></div>
<div><p class="dek">A new lesson every morning on the cells, proteins and tissues that shape a tumor. Each takes 5 to 10 minutes, with flashcards and a quiz. Follow along from Lesson 1 whenever you like.</p>
<p class="cta"><a class="button" href="{folder(published[0])}index.html">Start at Lesson 1</a><a class="button plain" href="#signup">Get it by email</a></p></div></div></section>
<section class="scene" data-stain="he" aria-label="Explore a tissue section"><div class="view" tabindex="0" role="group" aria-label="Tissue section, scrolls sideways on small screens">{scene.draw()}</div>
<div class="bench"><div class="wrap"><div class="stains" role="group" aria-label="Stain"><button type="button" data-stain="he" aria-pressed="true">H&amp;E</button><button type="button" data-stain="if" aria-pressed="false">Fluorescence</button></div>
<div class="chips" role="group" aria-label="Find a cell type">{chips}</div>
<p id="tell" role="status">Breast tissue: a normal duct on the left, a tumor on the right. Pick a cell type to find it, then switch the stain.</p></div></div></section>
<section class="wrap today"><div><p class="meta">Newest lesson · {nice_date(latest['date'])}</p><h2><a href="{folder(latest)}index.html">{escape(latest['title'])}</a></h2><p>{rich(latest['dek'])}</p>
<p><a class="button" href="{folder(latest)}index.html">Read Lesson {latest['number']}</a></p></div><div class="peek" aria-hidden="true">{"".join(GLYPHS[i["glyph"]] for i in latest["figure"]["items"][:6])}</div></section>
<section class="wrap wide" id="lessons"><h2>All lessons</h2><p class="lede">{len(published)} of {total} planned lessons {"is" if len(published) == 1 else "are"} out. Every one stays here for good.</p>{modules}</section>"""
    return page(config, config["name"], config["tagline"] + ". Follow along from Lesson 1.", body, 0, "", {"kind": "home", "cast": info})


def review_page(config, published):
    cards = [{"id": f"{l['number']}-{i}", "n": l["number"], "t": l["title"], "u": f"../{folder(l)}index.html", **c}
             for l in published for i, c in enumerate(l["cards"])]
    plain = "".join(f'<h2>{l["number"]}. {escape(l["title"])}</h2>{card_list(l["cards"])}' for l in published)
    body = f"""<header class="band lead"><div class="wrap"><h1>Flashcards</h1><p class="dek">Every card from every lesson. Cards you know come back later, and cards you miss come back tomorrow.</p></div></header>
<section class="wrap read"><div id="review-tools" hidden><label for="which">Cards from</label><select id="which" autocomplete="off"><option value="started">Lessons I’ve started</option><option value="all">All published lessons</option></select></div>
<div id="deck">{plain}</div><p class="small">Your progress is saved in this browser only.</p></section>"""
    return page(config, "Flashcards", "Review every flashcard from the course, spaced so it sticks.", body, 1, "review/", {"kind": "review", "cards": cards})


ALIASES = {"alpha": "a α", "keratin": "ck krt panck", "ESR1": "estrogen receptor", "PGR": "progesterone receptor", "ERBB2": "her2"}


def search_key(gene, names):
    """Words a visitor might type, without spaces or hyphens."""
    text = f"{gene} {names}"
    extra = " ".join(v for k, v in ALIASES.items() if k.lower() in text.lower())
    forms = [text, text.lower().replace("alpha-", "a"), text.lower().replace("alpha-", "α"), re.sub(r"\bKRT", "CK", text), extra]
    return "|".join(re.sub(r"[\s-]+", "", w).lower() for f in forms for w in [f, *f.split()])


def markers_page(config, published):
    seen = {}
    for l in published:
        for m in l["markers"]:
            seen.setdefault(m["gene"], []).append((l, m))
    rows = ""
    for gene in sorted(seen, key=str.lower):
        first = seen[gene][0][1]
        entries = "".join(f'<p>{rich(m["marks"])}. <span class="watch"><strong>Watch out:</strong> {rich(m["watch_out"])}</span> '
                          f'<a href="../{folder(l)}index.html">Lesson {l["number"]}</a></p>'.replace(".. ", ". ") for l, m in seen[gene])
        names = " ".join(m["name"] for _, m in seen[gene])
        rows += f'<div class="marker" data-find="{escape(search_key(gene, names))}"><h2>{escape(first["name"])} <code>{escape(gene)}</code></h2>{entries}</div>'
    body = f"""<header class="band lead"><div class="wrap"><h1>Markers</h1><p class="dek">Each protein taught so far: what it marks, and what it can be mistaken for.</p></div></header>
<section class="wrap wide"><div id="find-tools" hidden><label for="find">Find a protein or gene</label><input id="find" type="search" autocomplete="off" placeholder="CD45 or PTPRC"></div>
<div class="markers">{rows}</div><p id="none" role="status"></p></section>"""
    return page(config, "Markers", "A growing index of tissue and cancer markers, with their pitfalls.", body, 1, "markers/", {"kind": "markers"})


def build(root=ROOT, out=None):
    root = Path(root)
    out = Path(out or root / "docs")
    config, curriculum, published, _, problems = lessons.load(root)
    if problems:
        raise SystemExit("Not built:\n" + "\n".join(problems))
    if not published:
        raise SystemExit("Not built: nothing is published yet")
    planned = {l["number"]: l["title"] for m in curriculum["modules"] for l in m["lessons"]}
    modules = {m["id"]: m for m in curriculum["modules"]}
    shutil.rmtree(out, ignore_errors=True)
    pages = {"index.html": home(config, curriculum, published), "review/index.html": review_page(config, published),
             "markers/index.html": markers_page(config, published)}
    for lesson in published:
        pages[folder(lesson) + "index.html"] = lesson_page(config, modules[lesson["module"]], lesson, published, planned.get(lesson["number"] + 1))
    for name, html in pages.items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
    for asset in ("style.css", "app.js"):
        shutil.copy(ROOT / "src" / asset, out / asset)
    (out / ".nojekyll").write_text("")
    return pages


if __name__ == "__main__":
    print(f"Built {len(build())} pages in docs/")
    sys.exit(0)
