#!/usr/bin/env python3
"""
Build a dual-language (English + Traditional Chinese) ASS file for a
soft-subbed release.

The English events are copied unchanged. The Chinese events are re-merged with
merge_translation.py's burned-in-English layout (via remerge_from_zhtw), which
is designed to sit alongside English text: top lines and captions are moved
clear of it, and bottom dialogue stacks above it through the renderer's
collision handling. The Chinese events use copies of every style suffixed
" ZH", so the English styles stay untouched.

Chinese events whose text is identical to the English (romaji lyrics, untranslated
signs) and blanked drawings are left out, so nothing is shown twice.

Usage:
    python make_dual.py original.ass zh-TW.ass [output.ass]

Default output: "<original stem> en+zh-TW.ass" next to the original.
"""

import re
import sys
import tempfile
from pathlib import Path

from remerge_from_zhtw import build_translations
from merge_translation import merge

SUFFIX = " ZH"
LEAD_RE = re.compile(r'^(?:\{[^}]*\})*')


def read(path):
    return Path(path).read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n")


def section(lines, name):
    start = next(i for i, l in enumerate(lines) if l.strip().lower() == name)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("[")), len(lines))
    return start, end


def body(text):
    return re.sub(r'\{[^}]*\}', '', text).strip()


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    original, zhtw = Path(sys.argv[1]), Path(sys.argv[2])
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else original.with_name(original.stem + " en+zh-TW.ass")

    with tempfile.TemporaryDirectory() as tmp:
        burned = Path(tmp) / "burned.ass"
        merge(original, build_translations(original, zhtw), burned)
        zb = read(burned)
    src = read(original)

    # Styles: English styles unchanged + " ZH" copies from the burned-layout file.
    s0, s1 = section(src, "[v4+ styles]")
    z0, z1 = section(zb, "[v4+ styles]")
    zh_styles = []
    for l in zb[z0 + 1:z1]:
        if l.startswith("Style:"):
            name, rest = l[len("Style:"):].strip().split(",", 1)
            zh_styles.append(f"Style: {name}{SUFFIX},{rest}")
    style_block = [l for l in src[s0:s1] if l.strip()] + zh_styles + [""]

    # Events: all English events, then the translated Chinese events.
    e0, e1 = section(src, "[events]")
    src_ev = [l for l in src[e0 + 1:e1] if l.startswith(("Dialogue:", "Comment:"))]
    zb_ev = [l for l in zb[section(zb, "[events]")[0] + 1:] if l.startswith(("Dialogue:", "Comment:"))]
    if len(src_ev) != len(zb_ev):
        sys.exit(f"event count differs: {len(src_ev)} vs {len(zb_ev)}")

    zh_events = []
    for s_line, z_line in zip(src_ev, zb_ev):
        if not z_line.startswith("Dialogue:"):
            continue
        sf = s_line.split(",", 9)
        zf = z_line.split(",", 9)
        if len(zf) < 10:
            continue
        zb_text = body(zf[9])
        if not zb_text or zb_text == body(sf[9]) or re.search(r'\\p[1-9]', zf[9]):
            continue
        zf[3] = zf[3] + SUFFIX
        zh_events.append(",".join(zf))

    fmt = next(l for l in src[e0:e1] if l.startswith("Format:"))
    out_lines = (src[:s0] + style_block + src[s1:e0]
                 + ["[Events]", fmt] + src_ev + zh_events + [""] + src[e1:])
    out.write_text("\n".join(out_lines), encoding="utf-8-sig")
    print(f"Wrote {out}: {len(src_ev)} English events + {len(zh_events)} Chinese events")


if __name__ == "__main__":
    main()
