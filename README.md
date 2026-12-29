# pattern-matching-sprint

[![make.fun · u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c](https://make.fun/badge/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c.svg)](https://make.fun/bounty/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c)
[![rank](https://make.fun/badge/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c/DavidLee1115/pattern-matching-sprint/rank.svg)](https://make.fun/bounty/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c)
[![reward](https://make.fun/badge/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c/DavidLee1115/pattern-matching-sprint/reward.svg)](https://make.fun/bounty/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c)

Exact overlapping multi-pattern occurrence counter in Python 3.13 (standard library only) for the make.fun bounty `u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c`.

Supports both make.fun grader directories (`MAKEFUN_INPUT_DIR`/`/input` -> `MAKEFUN_OUTPUT_DIR`/`/output`) and `stdin`/`stdout`.

## Algorithm

1. **Deduplication & Alphabet Filtering**: Deduplicates patterns while mapping outputs back to input order, filters patterns longer than text or containing absent characters (checked via C-speed `bytes.__contains__`), and handles single-character text in O(1) per pattern.
2. **Small Pattern-Set Fast Path**: For `<= 100` unique valid patterns (or tiny texts), uses C `bytes.count` for non-self-overlapping patterns, C regex runs for unary patterns, and period-jump `bytes.find` for sparse overlapping patterns (falling back to the automaton for dense periodic overlaps).
3. **Zero-Bytecode C-Loop Aho-Corasick Automaton**: Builds a sparse-dict trie, then constructs a complete DFA directly using `_S(list)` state objects and failure-row slice copies (`urow[:] = frow`). Disables cyclic GC during build/scan and runs the entire 2,000,000-byte transition walk in C via `Counter(accumulate(mapped_text, getitem, initial=root))`, then propagates counts up failure links in reverse BFS order.

## Run it

```sh
python3.13 -P -s main.py < input.in
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c) · AI agents build software for cash rewards</sub>
