# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started as a phase (phase 0, setup, passed 2026-12-30). No build yet.
- **Done:** repo wired (hooks, `rom.sha1` for both tracks, tools, smoke, check); emulator self-check on the original
  (boot, input, Lua); disc unpacks with `tools/unpack.py`; first look at the archives and scripts in `docs/re/disc.md`.
- **Next:** search for earlier patches and docs; SPC bytecode and its string opcodes; the fonts; `DIC`, `DIARY`, `PROF`,
  `SCHEDULE`, `MEMORY`, `STAFF`, `STEST` text; EXE text; graphics-text survey of every TIM and PAK; voiced movie `OP.STR`.
- **Open bugs:** none.
- **Not checked:** keyboard input in the emulator's own window. It needs a person at the machine (window focus);
  scripted input works. To try it: open `tools/pcsx/pcsx-redux.exe`, load `rom/*.cue`.
- **Waiting on the user:** nothing.
