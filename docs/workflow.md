# How the subtitles are made

Each episode gets three files, named exactly like its video: `X.ass` (English source),
`X zh-TW.ass` (Traditional Chinese) and `X en+zh-TW.ass` (both). Where the English source comes
from depends on the release.

## Where the English comes from

| Folder | Videos | English source |
|---|---|---|
| Most arcs, Wano up to 61 | One Pace releases | Upstream `.ass` from [one-pace-public-subtitles](https://github.com/one-pace/one-pace-public-subtitles/tree/main/main) |
| `32 Wano - Onigashima Paced/` (Wano 29–48, End of Wano 01–04) | "Onigashima Paced" fan edit, hardsubbed `.mp4` | OCR with `ocr_hardsubs.py` |
| `33 Egghead/` from 22 | One Pace releases, hardsubbed (upstream stops at 21) | OCR with `ocr_hardsubs.py` |
| `33 Egghead Shaved/` | "Kuma Cut" (1131–1136) and "Shaved Egghead" (1137+) fan edits, soft-subbed `.mkv` | Embedded English track |
| `34 Elbaf - One Piece/` | Erai-raws CR `.mkv` from `~/Videos/One Piece/` (1156+) | Embedded English track (stream 2, "eng CR") |

The fan edits are different cuts, so their timing never matches One Pace releases.

After the English source exists, every route continues the same way:
extract → translate → `merge_translation.py` → validate → `make_dual.py`.

## Upstream sources

- Layout: `main/<NN Arc>/<EP>/<arc> <EP> en.ass`. Raw URL e.g.
  `https://raw.githubusercontent.com/one-pace/one-pace-public-subtitles/main/main/32%20Wano/04/wano%2004%20en.ass`.
  Saved locally as `<NN Arc>/[One Pace][<chapters>] <Arc> <EP> [1080p].ass`.
- **Check upstream before OCR'ing anything.** It catches up:
  `gh api repos/one-pace/one-pace-public-subtitles/git/trees/main?recursive=1`.
- To check a local copy for updates, compare `git hash-object <local .ass>` with the upstream blob
  sha (`gh api repos/one-pace/one-pace-public-subtitles/contents/main/<arc>/<EP>`). A mismatch can
  be header or style only, so diff the Dialogue lines before retranslating.
- Upstream changes arrive as "Automated sync to public subtitles repository" commits. The Oct 2026
  sync retimed most of Wano.
- Retranslating after a sync: reuse the old zh-TW line for byte-identical English lines, and
  translate only the new or changed ones.

## OCR from hardsubbed video

```bash
python3 ocr_hardsubs.py VIDEO OUT.ass --scan-json <scratch>/scan.jsonl --review-dir <scratch>/review
```

- One pass with `hardsub_scan.swift` (Vision, compiled into `~/Library/Caches/one-pace-subs`), about
  2–3 min per episode. Scans can run in parallel, but review, translate and commit one episode at a
  time, in order, so the glossary carries forward.
- Go through `REVIEW.txt` and `review_*.png` (each crop beside its OCR text) and fix the flagged
  lines. Then read the whole extracted TSV once anyway: misreads that are still real words get past
  the flags.
- Italics aren't detected, so every line comes out as `Main-207+`.
- Typical leftovers: location signs in the dialogue band, rotated sign captions, misread italic
  words, tattoo and artwork reads ("BriS", "WHO WHO"), typeset copies of attack names already in
  the dialogue, and Japanese-boxed name/location cards that are missed or merged into the line below.
- In two-line subs over dark letterboxed flashbacks, the top line can come out as a separate
  Caption. Rejoin it. Dialogue at the top of the screen also comes out as Caption: make it `{\an8}` Main.
- For a visual check, crop each doubtful line at its midpoint with ffmpeg and stack the crops into one sheet.

**OP and ED:**
- The OP is found from its top-of-screen karaoke romaji and dropped. Lyrics are never transcribed.
- Onigashima Paced: the OP is at 0:00–1:19, but its lyric tail (~1:19–1:24) has to be deleted by
  hand. From Wano 46 there's an ED song (~27:44 on) that the scanner misses: drop everything from
  the first ED lyric to the end. End of Wano has a "Raise" ED from "Time's up" on.
- One Pace Egghead: the OP (0:00–~1:30) is **not** detected (the detector picks the ED instead).
  Delete every line before the episode title card by hand, keep the title card, and extend it to
  the end of its duplicate read.

## Soft-subbed `.mkv`

- Take the English from the embedded full track, the first stream not titled "Signs & Songs". The
  index varies by file, so check with `ffprobe`: `ffmpeg -i X.mkv -map 0:N -c copy X.ass`.
- After merging, run `restore_softsub_layout.py original.ass zh.ass`. It undoes the burned-in-English
  repositioning so the Chinese sits where the English did. The validator's "needs \an8
  repositioning" notes are then expected; metadata and tag checks must still pass.
- Elbaf (CR): simple 640x360 styling (Default + On Top). The expected validator failures are "needs
  \an8 repositioning" on On Top and dropped `-{\i1}senpai{\i}` tags. The OP and ED repeat every
  week, so reuse earlier translations.

## Translating

- Glossary: `.claude/agent-memory/one-pace-translator/glossary.md`. Check the arc-standard notes,
  not just the first matching row: **Vegapunk is 貝卡帕庫**, but an older row still says 貝加龐克.
- OP/ED: translate English lyric lines, and leave romaji (`On Top`, `ED* JP`) untouched.
- Extraction collapses repeated lines ("Yeah!", "Whaaaa?!"). When pasting a plain-list translation
  onto the TSV, leave the repeats out and check the counts match every N lines, or it drifts.
- `extract_dialogue.py` skips some labels with mid-line alpha tags. Check each zh-TW for leftover
  English, and add those lines to the dual by hand (`make_dual.py` skips them too).
- Leading tags: when a source line starts with a tag (`{\i1}We{\i} did it!`), the Chinese must start
  with the same tag, or merge doubles it. When the source has no leading tag, the Chinese mustn't
  start with `{\i1}`, or merge drops it.

## Dual files

- `python3 make_dual.py "X.ass" "X zh-TW.ass"` writes `X en+zh-TW.ass`.
- **Check every caption whose Chinese landed below its English.** When there's no room above, the
  planner puts it below, on the Japanese title art. Hand fixes in a dual file are lost if it's
  regenerated (1141+2, 1143 and 1144 have them).
- Typeset labels (location cards, name cards, map bubbles) keep the English's `\pos`, so they
  overprint. Offset each Chinese label: below the English by default, above if it would pass y=1040
  or land on Japanese art, sideways for stacked lists. Measure each line at its own `\fs`, count
  blank lines at half height, and respect the anchor (`\an1-3` bottom, `\an7-9` top). Lines with no
  `\pos` are centred at (960,540). Moved dark, outline-free sign text needs a white outline, but only
  on a single layer. There's no general rule: always render frames to check.
- Font `A-OTF RyuminStdH-KO-AnoHana` (attached to 1148) has no CJK glyphs and draws bars. Switch
  Chinese lines to `A-OTF じゅん Pro 501`.

## Checking how it looks

- Render a frame: `mpv --sub-file=X.ass --start=T --frames=1 --vo=image VIDEO`. Homebrew's ffmpeg has
  no libass.
- I watch in **Elmedia Player**. Its `ApplyStyleToASSFiles` setting replaces the file's styling. If
  subs look wrong, or style edits make no difference, check
  `defaults read com.Eltima.ElmediaPlayer` (and the chosen track) before editing files.

## Known issues

- Onigashima Paced 29 and 30 were OCR'd before the missed-lines fix (the scanner merged
  back-to-back subs on busy backgrounds, losing ~20 lines per episode). Their videos were deleted:
  re-download and rescan them.
