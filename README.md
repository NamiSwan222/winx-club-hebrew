# Winx Club – Moonlight Quest: Hebrew translation (fan project)

A full Hebrew translation of **Winx Club – Moonlight Quest** (Balio Studio, Steam app 5189950; Unity 6000.3, IL2CPP)
for the [Tirgumim launcher](https://github.com/NamiSwan222/tirgumim). It covers all story dialogue and cutscene
subtitles, quests and side quests, NPC and combat lines, lore documents, menus, settings, tutorials, mini-games,
the arena, photo mode and the Wind Rider race. That is 6,593 texts (5,854 unique, about 55,000 English words),
translated by us.

Unofficial fan project, for personal use. Not affiliated with Rainbow or Balio Studio. This repository holds only
our tools, our Hebrew text and OFL fonts. There are no game files and no English text. Game files are changed only
through binary patches that are built on your PC.

Hebrew is active only when the game is started from the launcher ("שחק בעברית"). A Steam start stays English.

## Where the text is

1. **`StreamingAssets/Localization/loc.bytes`** ("GLOC", `tools/locfile.py`): 26 languages, each a block of three
   tables (A: 6,510 PC texts, B/C: console variants) of `(id, offset, length)` + UTF-8 text. The id is FNV-1a 32 of
   the key name; the key names (`CIN01_L001_STELLA`, `KEY_UI_...`) follow the last block and give the speaker.
   Language 1 is English. We replace the English block with Hebrew and keep the other languages as they are.
2. **Code literals** (`il2cpp_data/Metadata/global-metadata.dat`, version 39, 31 sections, `tools/metadata.py`):
   the game also hard-codes texts in many languages (arena, photo mode, race, mini-game HUD, menu tables). Every
   English one we found is the same text as a loc text. `tools/il2cpp_xrefs.py` finds which methods use each literal.
   `tools/extract.py` lists the candidates (4,249). Translators gave Hebrew for the English ones and `null` for
   other languages and developer text (`translation/he/literals.json`). Sentences and format strings used only by
   Assembly-CSharp are rewritten in the metadata. Single words go to the display labels (below).
3. **Scene default texts** (`tools/scenes.py`): TextMeshPro texts with no localization component in `level0` and
   `resources.assets` (mini-game HUD prefabs, save warning): `translation/he/scenes.json`. The other levels hold
   only developer placeholders, which the code overwrites.

## Repository layout: Hebrew only

- `translation/he/loc.json`: `{table + id (hex): Hebrew}`, e.g. `A7ffdd95c`.
- `translation/he/literals.json`, `scenes.json`: `{H(English): Hebrew | null}`. `H` (`tools/common.py`) is the
  first 16 hex digits of SHA-256 over the exact text's UTF-8 bytes.
- The English is regenerated from your install into gitignored `work/en`: `il2cpp_xrefs.py`, `extract.py`,
  `scenes.py`.
- `python tools/no_english.py` (or `--zip <pack>`) fails if any file holds a 6-word run or a whole sentence of game
  text.

## How it works in the game

- `version.dll` next to `WCMQ.exe` is the Tirgumim proxy (`tools/proxy`, Rust, the same code as Esports Manager
  2026; UnityPlayer imports VERSION.dll). Without `-tirgumim_he` it only forwards to the system DLL. With it, it
  redirects the game's file opens (`pack/redirect.cfg`) to our copies in `tirgumim\he\`: `loc.bytes`,
  `global-metadata.dat`, `resources.assets`, `sharedassets0.assets`, `level0`.
- Right-to-left: TextMeshPro has no bidi. The proxy hooks `TMP_Text.text` / `SetText` and reorders any text with
  Hebrew letters for a right-to-left paragraph (`rtl=tmp`). Latin and number runs stay left to right, and tags and
  `#Button` tokens are kept.
- Display labels (`labels.txt`, keyed by `H(English)` and `^H(UPPER)`): any English text that still reaches
  TextMeshPro whole, such as a single-word literal, is swapped for the Hebrew at display time.
- Glyphs: no game font has Hebrew except LiberationSans. `tools/fonts.py` adds the Hebrew letters of **Varela Round**
  (OFL, `fonts/src`) to the dynamic TMP font sources Philosopher and NotoSans-Regular (`sharedassets0`) and to
  NotoSansThai-Regular (`resources.assets`). NotoSansThai is in TMP's global fallback list, so every font, including
  the CFF font Marvin, finds Hebrew there.

## Build

```
python tools/il2cpp_xrefs.py        # literal -> methods (work/inventory)
python tools/extract.py             # English -> work/en
python tools/scenes.py              # scene default texts -> work/en/scenes.json
python tools/coverage.py            # exit 1 until 100%
tools\proxy\build.cmd version %CD%\work\proxy-target
python tools/build.py               # -> work/build + work/pack/files
tools\make-pack.cmd 1.0.0           # installed launcher --make-pack -> work/out/winx-club-he-1.0.0.zip
python tools/no_english.py --zip work\out\winx-club-he-1.0.0.zip
```

Translation workflow: `python tools/todo.py` writes batches to `work/todo/`. Translators write `work/done/` (brief:
`work/TRANSLATOR.md`, checked by `tools/check_done.py` and `tools/align_check.py`). The story review pass writes
`work/done/story-N-edit.json` (checked by `tools/check_edit.py`). `python tools/merge.py` merges everything.

In-game test before a release, without the launcher: `tools\test\wtest.ps1 backup | install | run | status | steam |
restore`. It places the pack's files by hand, after checking them against the zip, and starts `WCMQ.exe -tirgumim_he`
with the proxy log on. It also checks that a Steam start without the argument is English. Then it removes everything
and puts the save folder and settings back. Turn Steam Cloud off for the game first.

Tools used: UnityPy, fontTools, numpy, pefile (PyPI), Rust + MSVC for the proxy.
