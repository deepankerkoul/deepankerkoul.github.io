# 04 · Special elements

Copy-paste patterns for the site's reusable blocks. Each one is styled in `assets/style.css`. Search that file for the class name to change how it looks.

---

## CV timeline (chronology)

**Where:** `detailed_cv.html`, the `<details class="timeline">` block near the top.

It is a collapsible box, closed by default. Each milestone is one `<li>` in `<ol class="tl">`, **newest first**:

```html
<li><span class="when">Apr 2022 – Present</span><div><a href="#experience"><b>Manager - Product Development (AI/ML)</b></a><span>Zycus Infotech, Bangalore</span></div></li>
```

| Part | Meaning |
|---|---|
| `<span class="when">` | Date or date range, shown on the left |
| `<a href="#experience">` | The CV section the milestone links to: `experience`, `projects`, `policy`, `education`, `certifications`, `skills`, `courses`, `writing`, `volunteering` or `interests` |
| `<b>…</b>` | What: the role, degree, award or project |
| last `<span>` | Where: the organisation and place |

- **To add a milestone**, copy a line and paste it where it belongs in date order.
- **To remove one**, delete its line.
- **Summary line:** the text beside the "Timeline" label (`<span class="tl-hint">14 milestones, 2013 – present</span>`) is plain text. Update the count when you add or remove milestones.
- **To have it open by default**, change `<details class="timeline" id="timeline">` to `<details class="timeline" id="timeline" open>`.
- **To link straight to it open**, use `detailed_cv.html#timeline`. It still opens closed, but the page scrolls to it.

## CV entries

**A dated entry** (job, degree, policy project): a date column on the left, details on the right.

```html
<div class="cv-item">
  <div class="cv-when">Jun 2021 – Present</div>
  <div>
    <h3><a href="https://company.com">Company</a>, City</h3>
    <p class="cv-about">Optional grey description of the organisation.</p>
    <p class="cv-sub">Optional italic line, e.g. the degree name</p>
    <h4>Positions Held</h4>
    <ul class="roles">
      <li><span>Apr 2022 - Present</span> Role title</li>
    </ul>
    <h4>Experience Summary</h4>
    <ul>
      <li>An achievement.</li>
    </ul>
  </div>
</div>
```

Paste it inside the section's `<section class="cv-sec">`. Put newer entries first; a dashed line separates them automatically. `<h4>` gives the small grey upper-case sub-headings.

**A project card** (inside `<div class="cv-grid">` in Projects, two per row):

```html
<div><h3>Project name</h3><ul>
  <li>What it did.</li>
</ul></div>
```

**A skill** (inside `<ul class="skills">`): `<li>Skill name</li>` shows as a pill.

**A certification** (inside `<ul class="certs">`):

```html
<li><a href="CREDENTIAL LINK"><img class="badge" src="images/BADGE.png" alt="… badge" loading="lazy"></a>
  <div><a href="CREDENTIAL LINK"><b>Certification name</b></a><span>Issuer, Year</span></div></li>
```

With no badge image, use `<span class="badge-blank" aria-hidden="true"></span>` in place of the first link, which shows an empty circle.

**A course**, with an optional highlight:

```html
<li>Course name - Institution - <a href="CERT LINK">Certificate</a> <span class="topper">Course Topper Nationally</span></li>
```

For a specialisation, nest a `<ul>` of its courses inside the `<li>`.

---

## Tag filter and year columns (Curated Writings)

These are produced automatically from `data/posts.json` (see guide 03). You don't edit them in HTML. To change:

- **which tags exist and their labels:** `TAGS` in `scripts/update_site.py`;
- **the year column width** (currently 20:80): `.yr { grid-template-columns: 1fr 4fr; }` in `assets/style.css`. Try `1fr 3fr` for 25:75;
- **the filter from a link:** any link to `writings.html#tag=fiction` (or `tech`, etc.) opens the page already filtered.

## Homepage "Latest writing"

These are automatic: the three newest posts from Thought Bubble, The Reluctant Conservative and Medium, between `<!-- feed:… -->` markers. To change how many are shown, change the `[:3]` slices near the end of `scripts/update_site.py`.

## Instagram card

Instagram has no free public feed, so you choose the photos yourself:

1. Put up to 6 square photos (about 600×600) in `images/instagram/`, named by date, newest last alphabetically, e.g. `2025-03-dal-lake.jpg`.
2. Optionally link each to its post in `images/instagram/links.txt`:

   ```
   2025-03-dal-lake.jpg https://www.instagram.com/p/XXXXXXXX/
   ```

3. Push. The update rebuilds the card (the 6 newest by file name).

## Digital Garden list and graph (homepage)

- **Topic list:** the `<ol>` in the garden section. A topic with a link is `<li><a href="https://notes.deepankerkoul.com/…">Topic</a></li>`. A "coming soon" topic is `<li class="soon">Topic</li>`, which shows greyed out.
- **Graph drawing:** the `<svg class="graph">`. It is decorative and drawn by hand:
  - each topic is a dot `<circle cx="X" cy="Y" r="3.5"/>` with a label `<text x="X+8" y="Y+3">Name</text>`;
  - each connection is a `<line x1 y1 x2 y2/>` between two dots' centres;
  - `class="hub"` is the big centre dot, `class="mid"` the medium ones;
  - the drawing area is 310×215 (`viewBox`). Keep labels inside it.

## Numbered index list (Curated Writings on homepage and writings.html)

```html
<li><div><h3><a href="LINK">Title</a></h3>
  <div class="sub"><a href="LINK">Small link</a><a href="LINK">Another</a></div></div>
  <a class="go" href="LINK">Go to Title →</a></li>
```

The numbers (01, 02 …) are added automatically. The `sub` line is optional. Use `↗` in link text for links that leave the site and `→` for links within it.

## Buttons

```html
<a class="btn" href="…">Solid button</a>
<a class="btn ghost" href="…">Outline button</a>
```

## Boxes inside articles and book notes

| Block | Use |
|---|---|
| `<div class="end-cta">…</div>` | Newsletter sign-up box (copy one from any post; the form's `action` picks the Substack) |
| `<aside class="related"><span class="label">Related essay</span><a href="…">Title</a><p>…</p></aside>` | Link to a related piece |
| `<aside class="disclaimer"><h4>DISCLAIMER:</h4>…</aside>` | Disclaimer box on book notes |
| `<figure><img …><figcaption>…</figcaption></figure>` | Picture with caption |
| `<span class="label">TEXT</span>` | Small grey monospace label; wrap a word in `<b>` to make it accent-coloured |

## Dark and light mode

The **Dark/Light** button in the menu remembers the reader's choice. The first time someone visits, the site follows their device setting. Both colour sets are at the top of `assets/style.css` (see guide 01). Everything uses those colour variables, so changing one value updates the whole site.
