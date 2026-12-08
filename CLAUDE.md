# One Pace Subs

Traditional Chinese (zh-TW) subtitles for One Pace and other One Piece releases, plus dual
English + Chinese files. Folders follow One Pace's arcs (`NN Arc/`).

- **Read [docs/workflow.md](docs/workflow.md) before making or fixing an episode.** It covers where
  each arc's English comes from (upstream, OCR, embedded track), the scripts in order, and the traps.
- Translation goes through the `one-pace-translator` agent and its glossary in
  `.claude/agent-memory/one-pace-translator/`. Timing checks use `subtitle-timing-validator`.
- Name all three files exactly like the video: `X.ass`, `X zh-TW.ass`, `X en+zh-TW.ass`.
- Always render frames to check placement before committing.
