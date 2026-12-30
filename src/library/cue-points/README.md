# Cue points

**Status:** in [Cue points 0.29](../../../archived-builds/cue-points-0.29/README.md), emulator only. **Updated:** 26 December 2026

Up to 8 rekordbox cues on the browse knob. Why it works this way: [research/cue-points](../../../research/cue-points/README.md).

- `mods/cue_points/`: the mod. `payload/cue_points.c` reads the cues, loads the chosen one, jumps, and draws the list. `patch.py` names the nine places it changes.
- `cue-points.patch`: hooks for it in shared code (`c350_ui.c`, `c350_ui.h`, `c350_pcm.c`) and in `usbb_link`. Apply it after `list-view.patch`. It doesn't touch `quant_loops` or `beat_jump`, so it goes with In time 0.23 too.
- `clean-display.patch`: a fix on the mod itself, in 0.28. Apply it after `mods/cue_points`. It is separate so that the recipe of 0.25 still gives the same file.
- `cue-first.patch`: the chosen cue is loaded first, in 0.29. Apply it after `clean-display.patch`.
- `try_own_track.py`: opens the emulator with a track from the rekordbox collection. `list` shows the tracks with the most cues, `check ID` tries one on an unseen deck, `test ID` puts 8 test cues on it, on the virtual stick only, `songs 100` does that for a mixed playlist, and `open` opens the deck with it (`open slow`: at a real deck's estimated speed). rekordbox is only read.
- `tests/`: the emulator scripts. Their paths are those of the cloud workspace.

## Good to know when you change it

- **The deck's reader has one job at a time.** `0x0CD3E4D6` is 5 while it runs, 2 asks it to stop, 1 is idle. The flag at `0x0C7E4EED` means "started", not "finished".
- While our own load runs, Pioneer's code is put in its own waiting step (`0x0C7E4ED5`). Without that it overwrites the job.
- The job needs the track's number at `+0x14`. The last job has it, but not when that was a back-fill, so it is taken from the newest sector in memory.
- **A key put into the key words stays there for several passes.** Take it back on the next pass, or PLAY is pressed again and pauses the deck.
- At the CUE point, PLAY always starts from there. The mod silences that spot for a moment, lets the deck start, jumps, and puts the sound back.
- **Text sent while a long title scrolls is scrolled too.** Pioneer keeps the scroller's state in 17 bytes at `0x0C9B8AD0`. Put it at rest for your own rows and give it back afterwards.
- **Stock takes the reader back** when less than 150 sectors (2 seconds) are read ahead, and after a stopped read-ahead it starts the next one before we can. So it is put in its waiting step from the moment we ask (`cp_take_reader`), and a load begins only with enough in hand (`cp_drain` learns how much one costs).
- The first text row shows 12 characters, not 13.

## Tests

| Script | What it checks |
| --- | --- |
| `p1`, `p2` | sound in memory after a jump against the source file (`p2`: every sector, WAV) |
| `p3`, `p9` | from pause and from the CUE point; CUE afterwards |
| `p4` | loops, RELOOP, CUE, beat jump, LOOP DIVIDE, BPM LOCK alone |
| `p5a`, `p5b` | fast turn and push at once, repeated pushes, track changes, a track without cues |
| `p12`, `p14` with `an`, `an2` | the recorded sound: which bar is heard, and the gaps between beats; FLAC, M4A, AIFF |
| `p13` | loading while the deck stands still |
| `p20` | the list over a long scrolling title, and the title afterwards |
| `real_speed.py` | whether a computer can run the deck at a real deck's estimated speed |
| `tester.py` | the CDJ-350 Tester and the install check on this file |
| `symbols.py` | makes the same file again and writes its symbol table for the scripts |
