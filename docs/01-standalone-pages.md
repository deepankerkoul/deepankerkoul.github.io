# 01 · Editing standalone pages

Open the page's HTML file, change the text and push. This guide shows where each part of each page lives. For reusable blocks such as the CV timeline, see [04 · Special elements](04-special-elements.md).

## Title and link preview (every page)

At the top of each file, inside `<head>`:

```html
<title>Deepanker Koul</title>                                  ← browser tab
<meta name="description" content="…">                          ← search results
<meta property="og:title" content="…">                         ← preview on WhatsApp/LinkedIn/X
<meta property="og:description" content="…">
<meta property="og:image" content="https://deepankerkoul.com/images/portrait.jpg">
```

Keep `description` and `og:description` the same.

---

## Homepage — `index.html`

The homepage is made of these sections, in order. Search the file for the text shown in the left column to find each one.

| Search for | Section | Notes |
|---|---|---|
| `class="hero"` | Name, tagline, intro, two buttons, polaroid photo | Photo is `images/portrait.jpg`. The caption is the `<figcaption>`. |
| `id="subscribe"` | The two newsletter sign-up boxes | Each `<form action=…>` points at a Substack. |
| `Latest writing` | Three columns: Thought Bubble, Reluctant Conservative, Medium | **Automatic.** The lists sit between `<!-- feed:… -->` markers. You can edit the column headings and buttons outside the markers. |
| `<h2>Curated Writings` | Numbered list: Fiction, Non Fiction, Public Policy, Book Summaries | Each item is an `<li>`. See *Numbered index list* in guide 04. |
| `<h2>Book Notes` | Bookshelf of covers plus a short list below | See [02 · Book notes](02-book-notes.md). |
| `Digital Garden` | Garden blurb, topic list, graph drawing | See *Digital Garden list and graph* in guide 04. |
| `<h2>Elsewhere` | Instagram card and "Find me on" links | Instagram is automatic (see guide 04). The links are a plain `<ul class="linklist">`. |

To change the hero photo, replace `images/portrait.jpg` with a portrait-shaped picture (about 560×700) of the same name. It is also the site icon and the default link-preview image.

---

## Curated Writings — `writings.html`

| Part | What to edit |
|---|---|
| Header | `<h1>Curated Writings</h1>` and the `<p class="dek">` under it |
| Overview | The `<div class="prose">` with "Overview" |
| Category list | The `<ol class="index">` (same pattern as on the homepage) |
| All writing | **Automatic:** everything between `<!-- list:all -->` and `<!-- /list:all -->`. To change a post here, edit `data/posts.json` (see guide 03). |

The filter buttons and the year columns are produced by the updater from the tags in `data/posts.json`. The small script after the list makes the buttons work. Leave it in place.

## Fiction / Non Fiction / Public Policy — `pages/writing/writing_*.html`

Each page has a header (title and dek) you can edit, an automatic list between `<!-- list:fiction -->` (or `nonfiction` / `policy`) markers, and a button to the matching Medium or Substack page. Which posts appear on each page is decided by tags:

| Page | Lists posts tagged |
|---|---|
| `writing_fiction.html` | `fiction` |
| `writing_nonfiction.html` | `non-fiction` |
| `writing_policy.html` | `society-and-policy` |

The mapping is `TAG_PAGES` near the top of `scripts/update_site.py`.

## Book Notes index — `pages/writing/writings_BookSummaries.html`

- Cards: `<div class="bookgrid">`, one `<a class="bookcard">` per book (see guide 02).
- "Book Notes: What and Why?": an ordinary `<div class="prose">` text block.

## Detailed CV — `detailed_cv.html`

The CV is one page, built from these parts:

1. **Header**: name and contact line (`<div class="resume-contact">`, one `<span>` per item).
2. **Timeline**: the collapsible box (`<details class="timeline">`). See guide 04 → *CV timeline*.
3. **Section menu**: `<nav class="cv-nav">`. One link per section. Each `href="#id"` must match a section's `id`.
4. **Sections**: each is `<section class="cv-sec" id="…">` with an `<h2>`. Their ids are `experience`, `projects`, `policy`, `education`, `certifications`, `skills`, `courses`, `writing`, `volunteering` and `interests`.
5. **"Download Resume Instead"** box at the bottom (`<div class="end-cta">`).

To **add a bullet**, add an `<li>…</li>` inside the right `<ul>`. To **add a job, a degree or a project**, copy an existing block. The patterns are in guide 04 → *CV entries*.

To **add a new section**:

```html
<section class="cv-sec" id="awards">
  <h2>Awards</h2>
  <ul>
    <li>…</li>
  </ul>
</section>
```

…and add `<a href="#awards">Awards</a>` to the `cv-nav`.

The old CV pages in `pages/detailedCV/` now only redirect to sections of this page, so don't edit them. The capstone slides page `pages/detailedCV/public_policy/pgp_capstone_information_asymmetry.html` is still a real page.

---

## Menu and footer (on every page)

The top menu (`<span class="links">` inside `<header class="masthead">`) and the footer (`<footer class="footer">`) are copied into every page. To change one, use your editor's **find and replace across files** (VS Code: Ctrl/Cmd + Shift + H). Search for the exact old line and replace it with the new line. Remember that links differ by folder depth: `writings.html`, `../writings.html` and `../../writings.html` are the same link written from different folders.

Ported Substack posts get their frame from `scripts/post_template.html`. Change the menu there too, or the next update will bring the old menu back on those pages.

## Colours and fonts

Colours are set at the top of `assets/style.css`:

```css
:root {                 /* light mode */
  --paper: #fcfbf9;     /* background */
  --ink:   #1d1b18;     /* text */
  --accent:#b2391c;     /* links, buttons, highlights */
  …
}
[data-theme="dark"] {   /* dark mode */
  --paper: #000; --ink: #fff; --accent: #fff; …
}
```

If you change a colour here, change it in the notes site too so the two stay matched (see guide 05). Fonts are Source Serif 4 (text) and IBM Plex Mono (labels). They load from Google Fonts in each page's `<head>`.
