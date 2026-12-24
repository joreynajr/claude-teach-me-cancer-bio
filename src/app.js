"use strict";
(() => {
  const $ = (q, el = document) => el.querySelector(q), $$ = (q, el = document) => [...el.querySelectorAll(q)];
  const data = JSON.parse($("#data")?.textContent || "{}");
  const DAY = 864e5, WAITS = [1, 3, 7, 14, 30, 60];

  // Progress lives in this browser only. Read it fresh each time: another tab may have changed it.
  const plain = o => o && typeof o === "object" && !Array.isArray(o) ? o : {};
  let memory = "{}", saving = true;
  function load() {
    let all = {};
    try { memory = localStorage.getItem("slide-a-day") || memory; } catch { saving = false; }
    try { all = plain(JSON.parse(memory)); } catch { /* damaged: start again */ }
    return { cards: plain(all.cards), quiz: plain(all.quiz) };
  }
  function change(edit) {
    const all = load();
    edit(all);
    memory = JSON.stringify(all);
    try { localStorage.setItem("slide-a-day", memory); } catch { saving = false; }
  }
  const today = () => { const d = new Date(); return Math.floor((d - d.getTimezoneOffset() * 6e4) / DAY); };

  function el(tag, props = {}, ...kids) {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...kids);
    return node;
  }
  // Card text may hold **bold** and *italic*; build nodes, never HTML.
  function rich(node, text) {
    node.replaceChildren(...text.split(/(\*\*.+?\*\*|\*[^*\s][^*]*\*)/).filter(Boolean).map(t =>
      t.startsWith("**") ? el("strong", { textContent: t.slice(2, -2) }) : /^\*[^*]+\*$/.test(t) ? el("em", { textContent: t.slice(1, -1) }) : t));
  }
  function grade(id, knew) {
    change(({ cards }) => {
      const old = plain(cards[id]);
      if (knew && old.due > today()) return; // extra practice doesn't push a card further away
      const box = knew ? Math.min((old.box ?? -1) + 1, WAITS.length - 1) : 0;
      cards[id] = { box, due: today() + WAITS[box] };
    });
  }

  function deck(host, cards, whenDone) {
    const queue = cards.slice(), total = cards.length, missed = new Set();
    let flipped = false;
    const card = el("button", { type: "button", className: "flash" }), note = el("p");
    const again = el("button", { type: "button", className: "plain", textContent: "Show again" });
    const got = el("button", { type: "button", textContent: "Got it" });
    const draw = () => {
      card.classList.toggle("back", flipped);
      rich(card, flipped ? queue[0].a : queue[0].q);
      again.hidden = got.hidden = !flipped;
      note.textContent = flipped ? "Did you know it?" : `${queue.length} of ${total} left. Tap the card to see the answer.`;
    };
    const next = knew => {
      const c = queue.shift();
      if (!knew) { missed.add(c.id); queue.push(c); }
      if (!knew || !missed.has(c.id)) grade(c.id, knew);
      flipped = false;
      if (queue.length) { draw(); card.focus(); } else {
        const redo = el("button", { type: "button", className: "plain", textContent: "Go again" });
        redo.onclick = () => { deck(host, cards, whenDone); $(".flash", host).focus(); };
        const p = el("p", { textContent: whenDone(total, missed.size), tabIndex: -1 });
        host.replaceChildren(p, redo);
        p.focus();
      }
    };
    card.onclick = () => { flipped = !flipped; draw(); };
    again.onclick = () => next(false);
    got.onclick = () => next(true);
    host.replaceChildren(card, el("div", { className: "deckbar" }, note, again, got));
    draw();
  }

  if (data.kind === "lesson") {
    deck($("#deck"), data.cards.map((c, i) => ({ ...c, id: `${data.number}-${i}` })),
      (n, missed) => missed ? `Done. You missed ${missed} of ${n}; those come back tomorrow on the Flashcards page.` : `Done. You knew all ${n}.`);
    let answered = 0, right = 0;
    for (const q of $$(".question")) {
      const { answer, why } = data.quiz[q.dataset.q], buttons = $$("button", q);
      buttons.forEach((b, i) => b.onclick = () => {
        buttons.forEach(x => x.disabled = true);
        buttons[answer].classList.add("right");
        if (i === answer) right++; else b.classList.add("wrong");
        rich($(".why", q), why);
        if (++answered === data.quiz.length) {
          change(({ quiz }) => { quiz[data.number] = Math.max(right, quiz[data.number] ?? 0); });
          $("#score").textContent = `You got ${right} of ${answered}. ` + (saving ? "This lesson is marked as finished." : "Your browser is blocking storage, so progress isn’t saved.");
        }
      });
    }
  }

  if (data.kind === "review") {
    const host = $("#deck"), which = $("#which");
    $("#review-tools").hidden = false;
    const begun = () => { const { cards, quiz } = load(); return c => cards[c.id] !== undefined || quiz[c.n] !== undefined; };
    if (!data.cards.some(begun())) which.value = "all";
    const start = () => {
      const { cards } = load(), pool = which.value === "all" ? data.cards : data.cards.filter(begun());
      const dueOn = c => plain(cards[c.id]).due ?? 0;
      const due = pool.filter(c => dueOn(c) <= today());
      if (due.length) return deck(host, due, n => `Done for today. You reviewed ${n} ${n === 1 ? "card" : "cards"}.`);
      const days = Math.min(...pool.map(dueOn)) - today();
      const p = el("p", { textContent: pool.length ? `Nothing is due today. The next card is due ${days === 1 ? "tomorrow" : `in ${days} days`}.` : "Do a lesson’s flashcards or quiz and its cards appear here." });
      const more = el("button", { type: "button", className: "plain", textContent: "Practice anyway", hidden: !pool.length });
      more.onclick = () => deck(host, pool, n => `Done. You practiced ${n} cards.`);
      host.replaceChildren(p, more);
    };
    which.onchange = start;
    start();
  }

  if (data.kind === "markers") {
    const find = $("#find"), rows = $$(".marker");
    $("#find-tools").hidden = false;
    find.oninput = () => {
      const t = find.value.toLowerCase().replace(/[\s-]+/g, "");
      rows.forEach(r => r.hidden = !r.dataset.find.includes(t));
      $("#none").textContent = rows.every(r => r.hidden) ? "No match. Try the gene symbol. It may not have been taught yet." : "";
    };
  }

  if (data.kind === "home") {
    const scene = $(".scene"), tell = $("#tell"), intro = tell.textContent;
    const say = () => {
      const c = data.cast.find(x => x.kind === scene.dataset.find), glow = scene.dataset.stain === "if";
      if (!c) { tell.textContent = glow ? "Now each cell type carries its own marker, and the immune cells are easy to tell apart." : intro; return; }
      tell.replaceChildren(el("strong", { textContent: c.label }), `. ${c.line} ${glow ? `Shown here by ${c.marker}. ` : ""}`,
        c.url ? el("a", { href: c.url, textContent: `Read Lesson ${c.lesson}` }) : `Coming in Lesson ${c.lesson}.`);
    };
    $$(".stains button").forEach(b => b.onclick = () => {
      scene.dataset.stain = b.dataset.stain;
      $$(".stains button").forEach(x => x.setAttribute("aria-pressed", x === b));
      say();
    });
    $$(".chips button").forEach(b => b.onclick = () => {
      const off = scene.dataset.find === b.dataset.kind;
      if (off) delete scene.dataset.find; else scene.dataset.find = b.dataset.kind;
      $$(".chips button").forEach(x => x.setAttribute("aria-pressed", !off && x === b));
      if (!off) { // on a phone the cells may be out of view
        const view = $(".view"), at = $(`.view .${b.dataset.kind}`).firstElementChild.getBoundingClientRect();
        view.scrollTo({ left: view.scrollLeft + at.left + at.width / 2 - view.clientWidth / 2,
          behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
      }
      say();
    });
    if (matchMedia("(prefers-color-scheme: dark)").matches) $('.stains [data-stain="if"]').click();
    const { quiz } = load();
    for (const li of $$("[data-lesson]")) {
      const score = quiz[li.dataset.lesson];
      if (score !== undefined) $("span", li).replaceChildren(el("span", { className: "done", textContent: `Finished, ${score} of 5` }));
    }
  }

  // Coming back with the Back button can show an old copy of these pages.
  if (data.kind === "home" || data.kind === "review") addEventListener("pageshow", e => e.persisted && location.reload());
})();
