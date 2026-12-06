# test

[![CI](https://github.com/daqwankoenig/test/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/daqwankoenig/test/actions/workflows/ci.yml)

`test` is a small Python desktop word puzzle built with PySide6. The game starts
with the puzzle string `testtestedtestingtest` and asks, "Do you understand?"
The joke resolves to `Test tested testing Test.`: two people are both named
Test.

## Run

Install the application dependency, then run `main.py`:

```text
python -m pip install -r requirements.txt
```

```text
python main.py
```

## How to play

The hidden phrase is `TWO PEOPLE NAMED TEST`. Type guesses in the entry field
and press Enter. Guesses are lowercased and punctuation is treated as a
separator. A guess can reveal more than one word.

Accepted guesses:

- **TWO:** `two`, `2`, `pair`, `both`, `couple`
- **PEOPLE:** `people`, `person`, `persons`, `human`, `humans`, `someone`,
  `somebody`, `man`
- **NAMED:** `name`, `named`, `called`, `naming`, `proper noun`
- **TEST:** `test`, only after TWO, PEOPLE, and NAMED are revealed

The complete phrase can also be entered in one guess. Warm-only guesses show
encouraging feedback without revealing answer words; if a guess also matches an
answer equivalent, the answer discovery takes priority. Guess feedback clears
after about two seconds; revealed words remain visible.

## Solved state and replay

The window title is `test`, and the window remains fixed at 440 × 320. Before
solving, the top display reads `testtestedtestingtest`. After solving, the same
top display changes to `Test tested testing Test.`. The revealed phrase
`TWO PEOPLE NAMED TEST` remains below it; the solution sentence is not repeated
in a separate label.

The ending appears in this order:

1. Top display: `Test tested testing Test.`
2. Revealed phrase: `TWO PEOPLE NAMED TEST`
3. Punchline: `That’s it. That’s the whole game. You passed the test.`
4. **Play Again**

Play Again resets the phrase, discoveries, feedback, ending, and entry field
without closing the window.

## Developer tests

Run the project test suite with:

```text
python -m unittest discover -s tests
```

The game exposes named controls and content through Qt accessibility and sends
polite announcements when the theme or game state changes. Screen-reader output
can vary by platform and should be checked with the target assistive technology.

## Design principles

- Keep the game local, small, and understandable for a beginner.
- Develop in small checkpoints and implement only approved gameplay.
- Do not add lives, scores, gameplay countdown timers, multiple puzzles, AI, or
  online services unless those are explicitly approved later.
