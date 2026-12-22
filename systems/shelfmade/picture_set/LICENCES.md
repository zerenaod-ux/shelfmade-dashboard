# ShelfMade picture set: where the pictures come from and under which licence

Checked on 2026-12-22 (drawings round 4). Free sources only.

| Source | Used for | Licence | Where the licence was read |
|---|---|---|---|
| Tabler Icons 3.61.0 | `line_icons.json`: 258 outline icons, flattened to pen strokes by `build_set.py` | MIT | the `LICENSE` file inside the npm package `@tabler/icons` 3.61.0 (copied here as `LICENSE-tabler-icons.txt`); its `package.json` says `"license": "MIT"` |
| Noto Color Emoji font | every emoji picture (drawn by `wb_emoji.py` since 2026-12-14) | SIL Open Font Licence 1.1 | the font is installed by the build from the Ubuntu package `fonts-noto-color-emoji`; the font itself is not in this repo |
| Python package `emoji` 2.16.0 | `emoji_names.json`: only the plain names of emoji (Unicode CLDR short names) | BSD (package); the names are Unicode CLDR data | the package metadata; only names are copied, no pictures |
| Hand drawings | `wb_icons.py`: table, cage, light switch, shelves (2026-12-22) and the older ones | our own | drawn in this repo |

The MIT licence asks that the copyright notice and the licence text stay with copies of the icons: that is
`LICENSE-tabler-icons.txt` in this folder. Do not remove it while `line_icons.json` is here.

Looked at and NOT used (so their licences were not relied on): OpenMoji, Twemoji, Lucide, Phosphor, Material Symbols,
SVG Repo. Tabler alone covered the gaps, and one line-drawing style on the board is better than several.

To add a picture: add the Tabler icon name and the everyday names of what it plainly shows to `LINE` in `build_set.py`,
run the tool, LOOK at the drawing (a contact sheet, or `tools/wb_stills.py` on a script that uses it), then commit.
A Tabler icon that is a screen symbol and not the thing (their `table` is a grid, `switch` is two arrows, `school` is a
graduation cap) must not be listed under that thing's name.
