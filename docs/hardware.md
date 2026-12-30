# What is inside the CDJ-350

| Part | What it is | What it limits |
| --- | --- | --- |
| Main processor | Renesas SH7263, [200 MHz with floating point](https://www.renesas.com/en/products/sh7263) | everything except the final audio stage |
| Main memory | 32 MB | tracks, library, buffers |
| Free for mods | about 1.44 MB; about 1.05 MB with the Experimental build; at most about 0.27 MB with Wave view 0.30 (mods 584 KB, plus two preloaded cues of 1.9 s that take about 666 KB) | code plus any extra audio buffer |
| Flash | 4 MB; the packed firmware fills 49% of its space in stock 1.14 and 52% in Wave view 0.30 | firmware size; there is no room for a second system |
| Audio chip | [Freescale DSP56371](https://www.nxp.com/products/processors-and-microcontrollers/additional-architectures/digital-signal-processors/24-bit-symphony-dsp:DSP56371), 180 MHz, 4K words of program memory | tempo, MASTER TEMPO, jog |
| USB | one controller, switched between the stick port and the PC port | one job at a time |
| Display | two rows of 13 cells, 5 x 7 dots each, plus fixed symbols. The main processor sends every dot ([details](../research/display-dots/README.md)) | small pictures of 65 x 7 dots per row, on or off, no greys |
| Network | none | no Pro DJ Link |

Audio path: USB stick, decoder on the main processor, about 32 seconds of buffered audio, audio chip, output. The main processor hands over 84 samples (1.9 ms) at a time.

The mod project treats the stick port as full-speed USB, about 1.2 MB/s at best. The processor itself supports high speed (480 Mbit/s). **This has not been measured on a real CDJ-350.**

Sources: the [emulator's CDJ-350 notes](https://github.com/FruityLemonade/cdj-850-emulator/blob/main/docs/cdj350.md), the [mod project's firmware map](https://github.com/FruityLemonade/cdj-850-mods/blob/main/docs/cdj850-modding.md) (written for the closely related CDJ-850), and the linked chip pages.
