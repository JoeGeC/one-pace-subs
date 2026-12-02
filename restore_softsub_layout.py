#!/usr/bin/env python3
"""
Undo merge_translation.py's burned-in-English layout changes for SOFT-subbed
releases (e.g. the "Kuma Cut" mkvs in `33 Egghead Shaved/`).

merge_translation.py assumes the video has hardcoded English subtitles, so it
moves top/caption lines out of the way (\\an8\\pos stacking, MarginV=100 on
Narrator/Note), blanks \\p1 drawings and freezes animated dialogue. On a
soft-subbed release the Chinese track REPLACES the English one, so every line
should sit exactly where the English one did.

For each Dialogue line this keeps the source's metadata (layer, times, style,
margins, effect) and leading override/comment blocks, and takes only the
translated text from the merged file. Drawing lines and lines the merge
emptied keep the source line. [V4+ Styles] is copied from the source.

Usage:
    python restore_softsub_layout.py original.ass merged_zh.ass

Rewrites merged_zh.ass in place.
"""

import re
import sys
from pathlib import Path

LEADING_BLOCKS_RE = re.compile(r'^(?:\{[^}]*\})*')


def read_lines(path):
    return Path(path).read_text(encoding="utf-8-sig").split("\n")


def split_dialogue(line):
    head, _, rest = line.partition(": ")
    fields = rest.split(",", 9)
    return head, fields


def has_drawing(text):
    return re.search(r'\\p[1-9]', text) is not None


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    src_lines = read_lines(sys.argv[1])
    zh_path = Path(sys.argv[2])
    zh_lines = read_lines(zh_path)

    def events(lines):
        return [i for i, l in enumerate(lines) if l.startswith(("Dialogue:", "Comment:"))]

    src_ev, zh_ev = events(src_lines), events(zh_lines)
    if len(src_ev) != len(zh_ev):
        sys.exit(f"event count differs: source {len(src_ev)} vs zh {len(zh_ev)}")

    restored = kept_source = 0
    for si, zi in zip(src_ev, zh_ev):
        s_head, s_f = split_dialogue(src_lines[si])
        z_head, z_f = split_dialogue(zh_lines[zi])
        if s_head != "Dialogue" or len(s_f) < 10 or len(z_f) < 10:
            continue
        s_text, z_text = s_f[9], z_f[9]
        s_lead = LEADING_BLOCKS_RE.match(s_text).group(0)
        z_body = z_text[LEADING_BLOCKS_RE.match(z_text).end():]
        s_body = s_text[len(s_lead):]
        if has_drawing(s_text) or (s_body.strip() and not z_body.strip()):
            new_text = s_text
            kept_source += 1
        else:
            new_text = s_lead + z_body
        new = s_f[:9] + [new_text]
        line = "Dialogue: " + ",".join(new)
        if line != zh_lines[zi]:
            restored += 1
        zh_lines[zi] = line

    # Copy the source's style block verbatim (merge edits MarginV).
    def style_span(lines):
        start = next(i for i, l in enumerate(lines) if l.strip().lower() == "[v4+ styles]")
        end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("["))
        return start, end

    ss, se = style_span(src_lines)
    zs, ze = style_span(zh_lines)
    zh_lines[zs:ze] = src_lines[ss:se]

    zh_path.write_text("\n".join(zh_lines), encoding="utf-8-sig")
    print(f"Restored source layout on {restored} lines "
          f"({kept_source} kept verbatim from source) in {zh_path}")


if __name__ == "__main__":
    main()
