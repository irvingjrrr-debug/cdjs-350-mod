# Is Gabox Mel-Band RoFormer FV4 the right stem model?

**Status:** run on six of the owner's tracks, see [the test](../listening-test/README.md). **Updated:** 25 December 2026

## Answer

Yes, as a good first choice for splitting vocals from the rest **on your Mac**. Use the vocal version, `voc_fv4`, and start with **overlap 8**. Overlap 16 takes twice as long and the owner heard a gain only on Crazy Gang, a track that splits badly.

It cannot run on the CDJ-350: the model file alone is 913 MB, and the deck has 32 MB of memory.

## Three models are called FV4

| File | Made for | Reported by users |
| --- | --- | --- |
| **`voc_fv4`** | vocals | clean, full vocals; sometimes misses backing vocals |
| `inst_Fv4` | instrumental | full sound; sometimes leaves traces of vocals |
| `inst_Fv4Noise` | instrumental | fuller, but noisier |

All three are in [Gabox's collection](https://huggingface.co/GaboxR67/MelBandRoformers). For the deck, take the vocals from `voc_fv4` and make the instrumental by subtracting them from the original. The two parts then add up to the original track exactly.

It gives two parts, vocals and instrumental, which matches the [two-part plan](README.md). It does not split drums and bass.

## Overlap

Overlap is how many times each moment is processed and averaged. Time grows in step with it.

| Overlap | Quality | Five-minute track, standard software | Same, fastest Mac version |
| --- | --- | --- | --- |
| 2 | good | 9 minutes | 2.5 minutes |
| 4 | [the usual balance](https://github.com/nomadkaraoke/python-audio-separator/blob/main/docs/deton24-audio-separation-info-2026-03-15.md) | 19 minutes | 5 minutes |
| **8** | a little steadier; some call it overkill | 37 minutes | 10 minutes |
| 16 | very little more | 74 minutes | 19 minutes |

Times are estimates for a basic M3 MacBook Air, scaled from [one measured run](https://github.com/aipdv/fast-melroformer) of a model of the same size without overlap. A MacBook Pro should be faster. The fastest version has only been shown with that other model.

The quality notes come from a community guide for this type of model, not from tests of FV4 itself. The guide also says that high overlap can make instrumentals slightly duller.

**Same word, different meaning:** in some programs, including older versions of audio-separator and UVR, "overlap" is the step between pieces, so a higher number means *less* work. In audio-separator, use version 0.47 or later, where 8 means eight passes.

## Licence

Gabox's page states no licence. Private use on your own tracks is your call. Do not pass on the model, or build it into something you share, without asking Gabox.

## Alternatives

- **Gabox `voc_fv6` and the `fv7` betas:** described by users as better with backing vocals.
- **Kim's Mel-Band RoFormer:** listed as MIT-licensed, and the one the fastest Mac version already supports.
- **HTDemucs:** splits drums, bass, vocals and other, if four parts are wanted later.

## Next step

Listen to the [clips from six of your tracks](../listening-test/README.md), then time one full track on the Mac at overlap 8.
