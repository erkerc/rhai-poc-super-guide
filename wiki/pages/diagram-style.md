---
type: process
products: []
versions: []
sources:
  - guide/theme/diagram.py
  - guide/theme/deck.css
verified: 2026-12-31
confidence: agreed
---

# Diagram style

Every diagram in the guide looks like one of our slides. You describe it in a YAML file, and the build draws it. Nobody draws an SVG by hand: `make check` fails if a module contains one.

## Rules

- **One idea.** The title says it in a few words, the kicker in one sentence. Two ideas are two diagrams.
- **Few words in the picture.** A box has a title and at most one short line. Everything else goes into `tip`, which the bar under the picture shows when you point at a box.
- **Read from left to right,** or from top to bottom for layers. At most four columns.
- **Red marks the point of the picture:** one or two boxes, and the path of the request. The part that decides or controls is dark purple. The rest is white, gray or lavender.
- **Moving dots show the main path only.** Other lines stay lavender.
- **Icons come from `wiki/assets/icons`,** unchanged. Find one with `python3 tools/assets.py find gateway`. A black tile is a product, a white tile is a component ([[brand-assets]]).
- **Say what is a preview.** Use the chips `ga`, `tp`, `dp` and `no` (not run), as in the text of the module.
- Only facts that the module also states, with the same names. No customer names and no real host names.

The frame with the red lines, the header, the title and the Red Hat logo comes from the build. Don't add a second logo.

## Write one

Put the file next to the module, for example `guide/modules/11-my-topic/diagram.yaml`. Start from `guide/templates/module/diagram.yaml`.

```yaml
tag: MCP                                # after "Red Hat AI |"
title: One front door to every tool
kicker: The gateway checks who calls and records every call
height: 260                             # of the drawing area; the width is always 1664
nodes:
  - {id: agent, at: [0, 66, 380, 128], icon: software-and-technologies/robot, title: Agent, sub: Any framework, tip: "What the box does."}
  - {id: gw, at: [580, 0, 504, 260], kind: dark, title: MCP gateway, rows: [
      {text: "Who is calling?", tip: "Checks the token."},
      {text: Record every call, tip: "User, tool and server."}]}
lines:
  - {from: agent, to: gw, color: red, dot: true}
chips:
  - ga: MCP gateway
```

Quote every text with `:` or `?`, and write the chip `"no"` with quotes.

| Field of a box | Meaning |
| --- | --- |
| `at` | x, y, width, height |
| `kind` | `white` (default), `card` gray, `lav` lavender, `dark` purple, `red`, `ghost` dashed for "possible", `stop` for a refusal, `ok` for a good result |
| `title`, `sub`, `tip` | Title, small line, text for the bar |
| `icon`, `num` | An icon, or the number of a step |
| `rows`, `cols` | Parts inside a panel, in one or more columns |
| `tags`, `side` | A layer: its name on the left, its parts on the right. `span` makes a part wider |
| `size`, `small`, `flat` | Text sizes, and no shadow |
| `mono: true` | The small line is a path or a command |

| Field of a line | Meaning |
| --- | --- |
| `from`, `to` | The `id` of two boxes. Rows can have an `id` too |
| `color: red`, `dot: true` | The main path, with a moving dot |
| `side`, `x`, `y`, `mid` | Force a side (`lr`, `rl`, `tb`, `bt`) or a position |
| `path` | A list of points instead of `from` and `to` |
| `label` | A short text on the line |

Other fields: `note` (text next to the logo), `bar` (first text of the bar) and `labels` (free text at a position).

## Use it

- In `content.md`: `<!-- diagram: diagram.yaml -->`
- In `build.py`: `pt.slide(HERE / "diagram.yaml")`
- In `01-maas/page.html`: `%%DIAGRAM:name%%`
- The map on the start page is `guide/hub/map.yaml`. A box there also has `mod` and `link`.

## Check

The build stops when a text doesn't fit its box, a box leaves the drawing area or an icon is missing. Then look at the page in light and dark mode, and point at every box. The picture stays white in dark mode, like a slide. On a narrow screen it scrolls sideways.

## Animation

The dashes move, dots run along the red path, and light runs around the product tile in the banner, as on our title slide. All of it stops when the reader's system asks for reduced motion, and in print. Don't add other animations.

## See also

- [[brand-assets]]
- [[module-authoring]]
