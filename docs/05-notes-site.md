# 05 · The notes site (notes.deepankerkoul.com)

The notes site is a separate repository, **deepankerkoul/digital_garden_v2**, built with Quartz from your Obsidian notes. You write notes in Obsidian exactly as before. Only these three files control its look:

| File | Controls |
|---|---|
| `quartz.config.ts` | Site title, fonts, and the light and dark colours (`theme.colors.lightMode` / `darkMode`) |
| `quartz/styles/custom.scss` | Extra styling: the wordmark's full stop, link style, labels, sidebar, tag pills, footer buttons |
| `quartz.layout.ts` | The footer links (`Component.Footer({ links: { … } })`) |

## Colours

The names in `quartz.config.ts` map to the main site's colours like this:

| Quartz | Light | Dark | Main site (`assets/style.css`) |
|---|---|---|---|
| `light` (background) | `#fcfbf9` | `#000000` | `--paper` |
| `lightgray` (borders) | `#e2ded6` | `#2e2e2e` | `--rule` |
| `gray` (muted text) | `#8c877f` | `#8f8f8f` | `--muted` |
| `darkgray` (body text) | `#3b3730` | `#e6e6e6` | `--ink-2` |
| `dark` (headings) | `#1d1b18` | `#ffffff` | `--ink` |
| `secondary` (links) | `#b2391c` | `#ffffff` | `--accent` |
| `tertiary` (hover) | `#3f6b5c` | `#bdbdbd` | `--sage` |

When you change a colour on one site, change it on the other so they stay matched.

## Footer links

In `quartz.layout.ts`:

```ts
footer: Component.Footer({
  links: {
    "Main Website": "https://deepankerkoul.com",
    Medium: "https://medium.com/deepanker",
    …
  },
}),
```

## Previewing

```bash
npx quartz build --serve
```

Then open <http://localhost:8080>. The site deploys from the `v4` branch.
