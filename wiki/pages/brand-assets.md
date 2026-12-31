---
type: process
products: []
versions: []
sources:
  - wiki/assets/catalog.json
verified: 2026-12-30
confidence: documented
---

# Red Hat logos, icons and pictures

The pictures are in [wiki/assets](../assets/README.md), with a gallery in each folder. `catalog.json` lists every file with its name and source.

```bash
python3 tools/assets.py find gpu
python3 tools/assets.py find "openshift ai" --kind logo
```

| Folder | Content | Source |
| --- | --- | --- |
| `logos/` | Red Hat logo, for light and dark backgrounds | Red Hat presentation template |
| `logos/products/` | Product logos. `--light-bg` has black text, `--dark-bg` has white text | Product logo repository, July 2023 |
| `icons/products/` | Black tiles: products with a SKU | Icon repository, November 19, 2025 |
| `icons/components/` | White tiles: components inside products | Same |
| `icons/<topic>/` | Red icons for concepts, by topic | Same |
| `illustrations/` | Red Hat AI artwork, for light and dark pages | Red Hat AI session decks |
| `screenshots/rhoai-3.6/` | OpenShift AI 3.6 dashboard, without hostnames or user data | Our lab, December 2026 |

## Rules

- Never redraw, recolor, stretch or crop a logo, and never separate the hat from the wordmark. If a file is missing, write the product name in the Red Hat font.
- Leave clear space around a logo: at least the height of the "e" in "Red".
- Dark logo on a light background, light logo on a dark one.
- Icons stand for one concept and stay small, 36 to 100 pixels. Red icons may also be black or white. For large pictures use an illustration.
- Don't mix the tiles: black is a product that customers buy, white is a component.
- The product logo set is from 2023. It has no logo for Red Hat AI, Red Hat AI Inference or Connectivity Link, and it contains products that are no longer sold. The Red Hat Brand Portal has the current files; check there before you use a logo in public.
- The name and logos are Red Hat trademarks. The license of this repository doesn't cover them.

Diagrams have their own rules: [[diagram-style]].

## Colors and fonts

| Use | Value |
| --- | --- |
| Red Hat red | `#EE0000` |
| Dark banner | `#121213` |
| Deep purple, surfaces and rail | `#1B0D33` |
| Lavender, light surfaces | `#ECE8F6`, `#F3F2F5` |
| Generally Available | `#3E8635` |
| Technology Preview | `#5E40BE` |
| Developer Preview | `#A35200` |

Red Hat Display for headings, Red Hat Text for body text, Red Hat Mono for commands. The fonts are in `guide/theme/assets/fonts` and are part of every built page.

## Use a picture in a module

Icon of a section, from any folder under `icons/`:

```markdown
## Partition the GPU {#mig step icon="hardware/gpu" nav="MIG" num="2"}
```

Picture in the text. The build puts it into the page, so the page still works offline:

```markdown
![Model catalog in the dashboard](../../../wiki/assets/screenshots/rhoai-3.6/model-catalog.jpg)
```

## Add a picture

Put the file in the right folder, add a line to `catalog.json` with its source, and run `make assets`. Screenshots must not show hostnames, user names, tokens or customer data. Crop them, or use a clean project.
