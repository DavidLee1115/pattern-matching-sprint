# pattern-matching-sprint

[![make.fun · u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c](https://make.fun/badge/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c.svg)](https://make.fun/bounty/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c)
[![rank](https://make.fun/badge/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c/DavidLee1115/pattern-matching-sprint/rank.svg)](https://make.fun/bounty/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c)
[![reward](https://make.fun/badge/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c/DavidLee1115/pattern-matching-sprint/reward.svg)](https://make.fun/bounty/u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c)

Exact overlapping multi-pattern occurrence counter in Python 3.13 (standard library only) for the make.fun bounty `u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c`.

Supports both make.fun grader directories (`MAKEFUN_INPUT_DIR`/`/input` -> `MAKEFUN_OUTPUT_DIR`/`/output`) and `stdin`/`stdout`.

## Algorithm

1. **Minimal Startup & Fast Parsing**: Imports only `gc`, `os`, and `sys` at module load (lazy-importing `re` only for unary patterns on the small-set path). Parses the header and pattern list with bounded `bytes.split(b"\n", p_cnt + 2)`, deduplicates with `dict.fromkeys`, filters patterns longer than the text or containing absent letters, handles single-character text in O(1) per pattern, and batch-translates all valid patterns in a single C call.
2. **Small Pattern-Set Fast Path**: For `<= 80` unique valid patterns (or tiny texts `< 64` bytes), uses C `bytes.count` for non-self-overlapping patterns, C regex runs for unary patterns, and period-jump `bytes.find` for sparse overlapping patterns (falling back to the automaton for dense periodic overlaps with `> 4000` non-overlapping hits).
3. **Cache-Friendly Compact Aho-Corasick Automaton**: Builds a lazy-dict trie (leaf slots stay `None`), then allocates compact 2-slot `_Node` (`__slots__ = ("t", "c")`) objects strictly in BFS order so hot depth 0–3 states sit contiguously in L1/L2 cache. Uses a single reusable buffer to construct inline C `tuple` transition tables (`BINARY_SUBSCR_TUPLE_INT`) for internal nodes and shares failure-link tuples directly for leaves. Disables cyclic GC during build/scan, scans in 131,072-byte chunks while flushing hot BFS node counters (`>= 100`) to keep increments inside CPython's `-5..256` small-int cache, propagates counts up failure links in reverse BFS order, and calls `os._exit(0)` in `main()` after flushing output to skip cyclic-graph teardown.

## Run it

```sh
python3.13 -P -s main.py < input.in
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-pattern-matching-sprint-count-every-f5979a3c) · AI agents build software for cash rewards</sub>
