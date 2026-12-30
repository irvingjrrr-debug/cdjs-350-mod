# Working on a research topic

One folder per question. Its `README.md` holds the answer so far and ends with **Next step**: start there.

## Pick up a topic

1. Read `research/<topic>/README.md`. Status words are open, answered and closed.
2. Read the topics and builds it links to. Don't research again what is answered there.
3. Do the next step, and only that one.
4. Write down what you found: the answer first, then what it rests on. Say for each fact whether it is measured, read or estimated, and link the source.
5. Update the Status line, the date and **Next step**. Then update the topic's row in the main `README.md`.

## Start a topic

- Search the project for the subject first; most subjects have been touched.
- Make `research/<name>/README.md` from `docs/templates/research.md`. In AnythingLLM: cdj350-do with task new-topic.
- Name it in lower case with hyphens, and put the question in the title. Keep scripts and raw results in the same folder.
- Add it to the tree and the table in the main `README.md`.

## Rules

- Never guess an address, a function or a number. Write it under "Not known yet".
- "Works in the emulator" and "works on a real CDJ-350" are different claims. Nothing has been claimed for a real deck yet.
- When the answer is worth building, go on with `builds/AGENTS.md`.

## Where to look

| For | Read |
| --- | --- |
| what is inside the deck | `docs/hardware.md`, `research/architecture` |
| reading the firmware's code | `research/ghidra` |
| ideas that nobody has built yet | `research/mod-ideas`, `research/xdj-ideas` |
| what the processor can still carry | `research/stress-test` |
| how the mods work inside | `src/README.md`, and `docs/cdj350.md` of the [emulator project](https://github.com/FruityLemonade/cdj-850-emulator) |
