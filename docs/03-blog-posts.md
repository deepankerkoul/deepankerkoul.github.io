# 03 · Blog posts and tags

There are three kinds of post. Only hand-written ones need any work from you.

| Kind | Where the page is | What you do |
|---|---|---|
| **Substack** (Thought Bubble, The Reluctant Conservative) | Copied to `writing/<slug>.html` | Nothing. Publish on Substack and the daily update copies it, images included. |
| **Medium** | Stays on Medium; listed with a ↗ link | Nothing. The daily update adds it to the lists. |
| **Hand-written** (only on this site) | `writing/<slug>.html`, which you create | Follow the steps below. |

Every post, whatever its kind, has an entry in `data/posts.json`. That entry decides where it is listed and with which tags.

## The update

`scripts/update_site.py` runs on GitHub:

- every day at 02:17 UTC;
- whenever you push a change to `data/posts.json`, `scripts/` or `images/instagram/` on `main`;
- on demand: GitHub → *Actions* → *Update writing and feeds* → *Run workflow*.

It never deletes posts. A post that falls out of a feed stays listed.

## Writing a post by hand

**From Markdown:** `python3 scripts/md_to_html.py post "Essay.md"` makes the page and the `posts.json` entry in one step. Use front matter for `title`, `description`, `date`, `tags` and `newsletter`. Claude Code's **md-to-html** skill runs it for you. The manual steps are:


1. **Pick a slug**: short, lower-case, with hyphens, for example `notes-on-federalism`.
2. **Create the page**: copy `docs/templates/blog-post.html` to `writing/notes-on-federalism.html` and replace everything in CAPITALS:
   - In `<head>`: the title, the one-line summary (three places) and the slug in the `canonical` and `og:url` links.
   - In the header: the back link (Fiction / Non Fiction / Public Policy page), the title, the summary, the date, the tag chips and the read time.
   - The body goes inside `<article class="prose">`. The template shows headings, links, a picture with caption, a quote and a list. Pictures go in `images/writing/<slug>/`.
   - The sign-up box at the end points to Thought Bubble. Change it to Reluctant Conservative if that fits better, or delete it.
3. **Add it to `data/posts.json`**: add an entry anywhere in the list (the updater re-sorts it by date):

   ```json
   {
     "id": "local:notes-on-federalism",
     "slug": "notes-on-federalism",
     "title": "Notes on Federalism",
     "date": "2027-01-15",
     "source": "deepankerkoul.com",
     "tags": ["non-fiction", "society-and-policy"],
     "url": "writing/notes-on-federalism.html",
     "external": false,
     "excerpt": "One-line summary shown under the title in lists.",
     "minutes": 6
   }
   ```

   - `id` must start with `local:` and be unique.
   - `date` is `YYYY-MM-DD`.
   - `source` is the small red label in lists.
   - `minutes` is the read time; leave it out to hide it.
   - Mind the commas: every entry except the last is followed by `,`.
4. **Push.** The update runs because `data/posts.json` changed. Within a few minutes the post appears on Curated Writings, in the right year, and on each category page that matches its tags.

To list a post that lives somewhere else (a guest essay, say), use the same entry with `"url": "https://…"` and `"external": true`. You don't need to create a page.

## Tags

The four tags are:

| Tag id (in `posts.json`) | Shown as | Also lists the post on |
|---|---|---|
| `fiction` | Fiction | Fiction page |
| `non-fiction` | Non-fiction | Non Fiction page |
| `tech` | Tech | (filter only) |
| `society-and-policy` | Society and Policy | Public Policy page |

**To change a post's tags**, edit its `"tags"` list in `data/posts.json` and push. A post can have any number of tags. Your edits are never overwritten.

**New Substack and Medium posts get starting tags automatically**:

- Reluctant Conservative posts: `non-fiction` and `society-and-policy`.
- Thought Bubble posts: `non-fiction`.
- Medium posts: `fiction` if Medium-tagged fiction or short-story, otherwise `non-fiction`. Medium topics such as technology or AI add `tech`, and topics such as politics, policy or India add `society-and-policy`.

Check new posts now and then, and adjust their tags in `posts.json`.

**To add a new tag** (say `poetry`), edit `scripts/update_site.py`:

```python
TAGS = {"fiction": "Fiction", "non-fiction": "Non-fiction", "tech": "Tech",
        "society-and-policy": "Society and Policy", "poetry": "Poetry"}
```

Tag your posts with it in `posts.json` and push. The filter button appears on its own; buttons only show for tags that have at least one post. To give a tag its own page as well, copy one of `pages/writing/writing_*.html`, change its `<!-- list:… -->` markers to a new key, and add a line to `TAG_PAGES` in the same script.

## Fixing or hiding a post

The updater refreshes the title, date and summary of any post that is still in its Substack or Medium feed (roughly the newest 10–20 on each). It always keeps your **tags** and the Medium **kind** label (for example `"kind": "Book review"`).

- **Wrong title, summary or date**: fix it on Substack or Medium. For an older post that has left the feed, edit it in `posts.json`.
- **Remove a post from the lists**: delete its entry from `posts.json`, and for a Substack copy also delete `writing/<slug>.html`. A post still in a feed will come back, so unpublish it there first.
- **Edit the text of a Substack copy**: edit it on Substack. The updater rebuilds `writing/<slug>.html` from Substack on every run, so local edits to those files don't last. Hand-written posts (`local:` ids) are never touched.
