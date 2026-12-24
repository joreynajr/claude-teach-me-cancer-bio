#!/usr/bin/env python3
"""Write the email for one published lesson: out/REFERENCE.json with subject, html and text.

    python3 tools/mail.py 1 20261225-L1-1      (lesson number, then the group reference from subscribers.py)
"""
import json
import sys
from html import escape

import lessons
from build import folder, recall, rich

INK, PINK, HOT = "#2a1a4d", "#fde3ec", "#c2134f"


def make(number, ref, root=lessons.ROOT):
    config, curriculum, published, _, problems = lessons.load(root)
    if problems:
        raise SystemExit("\n".join(problems))
    found = [l for l in published if l["number"] == number]
    if not found:
        raise SystemExit(f"Lesson {number} is not published")
    lesson = found[0]
    url = config["site_url"] + folder(lesson)
    h = lambda t: f'<h2 style="font-size:20px;margin:28px 0 8px">{escape(t)}</h2>'
    out = [f'<div style="max-width:620px;margin:auto;font:17px/1.6 Georgia,serif;color:{INK}">',
           f'<p style="margin:0">Lesson {number}, about {lessons.minutes(lesson)} minutes</p>',
           f'<h1 style="font-size:30px;line-height:1.15;margin:6px 0 10px">{escape(lesson["title"])}</h1>',
           f'<p><a href="{url}" style="color:{HOT}">Read it on the site</a> for the drawings, flip cards and a scored quiz. Or read it all here.</p>'
           if config["live"] else "",
           f'<p style="background:{PINK};padding:14px 18px"><b>If you remember one thing:</b> {rich(lesson["key_idea"])}</p>']
    for section in lesson["sections"]:
        out.append(h(section["heading"]))
        for block in section["body"]:
            out.append("<ul>" + "".join(f"<li>{rich(x)}</li>" for x in block["list"]) + "</ul>" if isinstance(block, dict)
                       else f"<p>{rich(block)}</p>")
    out += [h("On your slide")] + [f"<p>{rich(p)}</p>" for p in lesson["on_your_slide"]]
    out += [h("Markers to know"), "<ul>"]
    out += [f'<li><b>{escape(m["name"])}</b> ({escape(m["gene"])}): {rich(m["marks"])}. <i>Watch out:</i> {rich(m["watch_out"])}</li>' for m in lesson["markers"]]
    out += ["</ul>", h("Flashcards"), "<p>Answer in your head. The answers are at the end.</p><ol>"]
    out += [f"<li>{rich(c['q'])}</li>" for c in lesson["cards"]] + ["</ol>"]
    old = recall(lesson, published)
    if old:
        out += [h("From earlier lessons"), "<ul>"] + [f"<li>{rich(o['card']['q'])} (Lesson {o['lesson']['number']})</li>" for o in old] + ["</ul>"]
    out += [h("Quiz"), "<ol>"]
    out += ['<li style="margin-bottom:12px">' + rich(q["q"]) + "".join(f"<br>{'ABCD'[i]}. {rich(o)}" for i, o in enumerate(q["options"])) + "</li>" for q in lesson["quiz"]]
    out += ["</ol>", h("Answers"), "<p><b>Quiz</b></p><ol>"]
    out += [f"<li>{'ABCD'[q['answer']]}. {rich(q['why'])}</li>" for q in lesson["quiz"]]
    out += ["</ol><p><b>Flashcards</b></p><ol>"] + [f"<li>{rich(c['a'])}</li>" for c in lesson["cards"]] + ["</ol>"]
    if old:
        out += ["<p><b>From earlier lessons</b></p><ul>"] + [f"<li>Lesson {o['lesson']['number']}: {rich(o['card']['a'])}</li>" for o in old] + ["</ul>"]
    out.append('<p style="font-size:14px;margin-top:32px">Claude, an AI model, writes these lessons from textbook-level knowledge. No human expert reviews them, '
               'and they are not medical advice. To stop getting them, reply “unsubscribe”.<br>'
               f'Ref {escape(ref)}</p></div>')
    text = (f"Lesson {number}: {lesson['title']}\n\n{lesson['dek']}\n\nIf you remember one thing: {lesson['key_idea']}\n\n"
            + (f"Read it: {url}\n\n" if config["live"] else "") + f"To stop getting these, reply \"unsubscribe\".\nRef {ref}").replace("**", "")
    return {"subject": f"{config['name']}, Lesson {number}: {lesson['title']}", "html": "\n".join(out), "text": text}


if __name__ == "__main__":
    n, ref = int(sys.argv[1]), sys.argv[2]
    target = lessons.ROOT / "out" / f"{ref}.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(make(n, ref), ensure_ascii=False, indent=1), encoding="utf-8")
    print(target)
