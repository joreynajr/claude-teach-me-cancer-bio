# How to write a lesson

One lesson is one JSON file: `lessons/NNN-slug.json`. `python3 tools/check.py` enforces the
shape and the length. This page covers what a script cannot check.

## The reader

A computational spatial biologist at a cancer center. Fluent in data, clustering and gene panels;
**not** formally trained in histology or immunology. Works mostly on lung and breast cancer,
especially triple-negative breast cancer (TNBC). Followers may know less, so define every term the
first time it appears in the course, in the same sentence.

## What a good lesson does

- Teaches **one idea**. If the title needs an "and" between unrelated things, split it.
- Stays at **textbook level**: settled knowledge found in Alberts, Weinberg, Janeway/Abbas, Robbins or
  a histology text. No individual papers, no "a recent study showed", no trial news, no preprints.
- Takes **5 to 10 minutes** including cards and quiz. The checker computes this.
- Says what things **are**, then what they **do**, then what they **look like in tissue**.
- Uses lung or breast as the example whenever there is a choice.
- Is honest about nuance. Markers are almost never perfectly specific; say what else expresses them.
  Use "about", "most", "usually" where the biology calls for it. If you are not sure of a number, leave
  the number out.
- Is written plainly. Short sentences, active verbs, no hype, no rhetorical questions, no
  "in this lesson we will". One comparison is welcome where it explains; decoration is not.
- Gives no medical advice.

## Accuracy rules

1. Every factual sentence must be something you could point to in a standard textbook.
2. After drafting, reread the lesson as a hostile histopathologist and immunologist. Check each marker,
   gene symbol, direction of effect, cell of origin, location and number. Fix or delete.
3. Each quiz question has exactly one defensible answer. Each wrong option must be clearly wrong, and
   the `why` must say why the right one is right.
4. Human gene symbols are upper case (`PTPRC`). Give the protein name people say aloud and the gene
   symbol people see in a panel.

## Fields

```jsonc
{
  "number": 1,
  "slug": "four-tissues",            // lower case, hyphens; matches the file name
  "title": "…",                      // under 60 characters, sentence case
  "dek": "…",                        // one sentence, under 170 characters
  "module": "reading-tissue",        // id from curriculum.json
  "key_idea": "…",                   // the one thing to remember, 1-2 sentences
  "sections": [                      // 3 to 5 sections, 550-900 words in total
    {"heading": "…", "body": ["paragraph", "paragraph", {"list": ["item", "item"]}]}
  ],
  "figure": {                        // exactly one of the three types below
    "type": "cast | steps | layers",
    "title": "…",
    "items": [{"glyph": "tcell", "name": "…", "note": "…", "markers": ["CD3E", "CD8A"]}]
  },
  "on_your_slide": ["paragraph"],    // 1-3 paragraphs: how to find this in spatial data, and what fools you
  "markers": [                       // 3 to 8 proteins worth knowing from this lesson
    {"name": "CD45", "gene": "PTPRC", "marks": "…", "watch_out": "…"}
  ],
  "cards": [{"q": "…", "a": "…"}],   // 6 to 8 flashcards; answers under 35 words
  "quiz": [                          // exactly 5
    {"q": "…", "options": ["…","…","…","…"], "answer": 0, "why": "…"}
  ],
  "read_more": [{"book": "…", "topic": "…"}]  // 1-3 textbooks plus the topic to look up; never page or chapter numbers
}
```

Text may use `**bold**` for a term being defined and `*italic*`. No other markup, no HTML, no links.
Vary the position of the right quiz answer, and don't make it the longest option every time.

### Figures

- `cast`: 3 to 8 cells or parts, each with its glyph, a short note and up to 3 markers.
- `steps`: 3 to 6 stages in order.
- `layers`: 3 to 6 bands from top (surface, lumen) to bottom (deep). A cross-section.

Notes are under 20 words. Glyphs: `columnar` `ciliated` `goblet` `squamous` `cuboidal` `luminal`
`myoepithelial` `basal` `tumor` `pneumocyte1` `pneumocyte2` `tcell` `bcell` `plasma` `nk`
`macrophage` `dendritic` `neutrophil` `mast` `fibroblast` `collagen` `vessel` `adipocyte` `muscle`
`nerve` `membrane` `cartilage` `antibody` `receptor` `dna`. Whole breast ducts: `luminal`
(normal), `ducthyper`, `ductatypia`, `ductinsitu`, `ductinvasive`.

Earlier flashcards are brought back for review automatically; don't repeat them by hand.
