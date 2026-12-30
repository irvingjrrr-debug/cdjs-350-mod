# Why can't the CDJ-350 open a computer's drive over the rear USB port?

**Status:** answered in the emulator. **Updated:** 25 December 2026

## Answer

USBdjLink in Experimental 0.16 has wrong addresses for the CDJ-350: one for the FAT cache and two for cache functions. It also tests a "mounted" value for 0, although that value is only ever 1 or 2. The deck therefore lists the drive and never opens it.

[link-c-trial.patch](link-c-trial.patch) corrects these. The fix is in [Experimental 0.17](../../archived-builds/experimental-0.17/README.md); build 0.16 is unchanged.

## What it rests on

Measured in the emulator, with the tester's own drive server on the cable:

- 0.16: drive listed, 0 reads.
- With the patch: a rekordbox library opened, browsed and played at normal speed. 7,677 reads, 0 errors in the full test run.

## Not known yet

- Whether it works on a real deck.
- exFAT drives over the cable did not open, even with the patch.
- The drive list flickers in the trial.

## Next step

Try 0.17 on a real deck.
