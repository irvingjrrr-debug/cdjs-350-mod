# Can the CDJ-350 separate or play stems?

**Status:** answered on paper, nothing built. **Updated:** 25 December 2026

## Answer

- **Separating on the deck: no.** A current separation model (HTDemucs) needs [about 1.1 GB of memory](https://huggingface.co/StemSplitio/htdemucs-onnx). The deck has 32 MB. Even a Raspberry Pi 5 only [about keeps up with real time](https://github.com/MrPatben8/OpenDeck/blob/main/docs/FEATURES.md) and slows down when hot.
- **Playing stems made on the Mac: looks possible.** This is how the CDJ-2000NXS and NXS2 mods do it, and decks4all too.

## Proposed design

1. A Mac tool splits each track and writes one prepared file with two stereo parts: vocals and instrumental.
2. The deck reads both, and the main processor mixes them before the audio chip.
3. Two buttons mute vocals or instrumental.

| | Two parts | Four parts |
| --- | --- | --- |
| Reading from USB, uncompressed 16-bit | 0.35 MB/s | 0.71 MB/s |
| Share of a 1.2 MB/s limit | 29% | 59% |
| Extra buffer | about 6 s fits in free memory next to the Experimental build | 2 s for each of three extra parts |

Two parts are the sensible start. Four parts leave little margin for slow sticks.

The second part needs its own buffer so that a mute is heard at once. The deck buffers up to 32 seconds, so audio mixed too early would keep playing the old balance. The CDJ-2000NXS mod had to [solve the same problem](https://lennartpas.nl/mods/cdj-2000nxs/guide/).

## Not known yet

- Real USB speed on a CDJ-350.
- How loops and cues behave with two buffers.

## Next step

First prove two-part mixing in the emulator with one prepared track. Build the Mac tool after that. The suggested model for the split is [Gabox voc_fv4](gabox-fv4.md).
