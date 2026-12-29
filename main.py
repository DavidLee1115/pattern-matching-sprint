import gc
import os
import re
import sys
from collections import Counter
from itertools import accumulate
from operator import getitem


class _S(list):
    __slots__ = ()
    __hash__ = object.__hash__
    __eq__ = object.__eq__


def _min_period(p):
    m = len(p)
    if m <= 1:
        return m
    pi = [0] * m
    j = 0
    for i in range(1, m):
        b = p[i]
        while j > 0 and p[j] != b:
            j = pi[j - 1]
        if p[j] == b:
            j += 1
        pi[i] = j
    return m - pi[m - 1]


def _count_single(text, p):
    m = len(p)
    n = len(text)
    if m > n:
        return 0
    if m == 1:
        return text.count(p)
    if m == n:
        return 1 if text == p else 0
    d = _min_period(p)
    if d == m:
        return text.count(p)
    b0 = p[0]
    if p == bytes((b0,)) * m:
        pat = re.compile(re.escape(bytes((b0,))) + rb"{" + str(m).encode() + rb",}")
        mm1 = m - 1
        total = 0
        for run in pat.findall(text):
            total += len(run) - mm1
        return total
    c0 = text.count(p)
    if c0 == 0:
        return 0
    if c0 <= 4000:
        cnt = 0
        pos = text.find(p)
        find = text.find
        while pos != -1:
            cnt += 1
            pos = find(p, pos + d)
        return cnt
    return -1


def _ac_count(mapped_text, alpha, patterns):
    # patterns: unique non-empty bytes over alphabet 0..alpha-1
    children = [{}]
    term = [-1]

    for pi, p in enumerate(patterns):
        u = 0
        for c in p:
            ch = children[u]
            v = ch.get(c)
            if v is None:
                v = len(children)
                ch[c] = v
                children.append({})
                term.append(-1)
            u = v
        term[u] = pi

    n_states = len(children)
    S = _S
    root = S()
    objs = [None] * n_states
    objs[0] = root
    fail = [root] * n_states
    root[:] = [root] * alpha

    q = []
    for c, v in children[0].items():
        nv = S()
        objs[v] = nv
        root[c] = nv
        q.append(v)

    head = 0
    while head < len(q):
        u = q[head]
        head += 1
        frow = fail[u]
        urow = objs[u]
        urow[:] = frow
        ch = children[u]
        if ch:
            for c, v in ch.items():
                nv = S()
                objs[v] = nv
                urow[c] = nv
                fail[v] = frow[c]
                q.append(v)

    # Whole-text scan runs completely in C
    counts = Counter(accumulate(mapped_text, getitem, initial=root))
    cget = counts.get

    # Propagate counts up failure links in reverse BFS order
    for u in reversed(q):
        h = cget(objs[u])
        if h:
            fo = fail[u]
            counts[fo] = cget(fo, 0) + h

    out = [0] * len(patterns)
    for u in q:
        pi = term[u]
        if pi >= 0:
            out[pi] = cget(objs[u], 0)
    return out


def solve_bytes(data):
    if b"\r" in data:
        data = data.replace(b"\r", b"")
    lines = data.splitlines()
    if not lines:
        return b""
    p_cnt = int(lines[0])
    raw_pats = lines[1:1 + p_cnt]
    text = lines[1 + p_cnt]
    tlen = len(text)

    uniq_pats = []
    pat_to_uid = {}
    out_map = [0] * p_cnt
    for i, p in enumerate(raw_pats):
        uid = pat_to_uid.get(p)
        if uid is None:
            uid = len(uniq_pats)
            pat_to_uid[p] = uid
            uniq_pats.append(p)
        out_map[i] = uid

    uans = [0] * len(uniq_pats)

    present = [c for c in range(97, 123) if bytes((c,)) in text]
    alpha = len(present)

    if alpha == 1:
        ch = present[0]
        for uid, p in enumerate(uniq_pats):
            m = len(p)
            if m <= tlen and p == bytes((ch,)) * m:
                uans[uid] = tlen - m + 1
        return ("\n".join(str(uans[u]) for u in out_map) + "\n").encode("ascii")

    absent = None
    if alpha < 26:
        pset = set(present)
        absent = bytes(c for c in range(97, 123) if c not in pset)

    valid_uids = []
    valid_pats = []
    for uid, p in enumerate(uniq_pats):
        if len(p) > tlen:
            continue
        if absent is not None and any(b in p for b in absent):
            continue
        valid_uids.append(uid)
        valid_pats.append(p)

    n_valid = len(valid_uids)
    if n_valid == 0:
        return ("0\n" * p_cnt).encode("ascii")

    if n_valid <= 100 or tlen < 64:
        dense_uids = []
        dense_pats = []
        for uid, p in zip(valid_uids, valid_pats):
            c = _count_single(text, p)
            if c >= 0:
                uans[uid] = c
            else:
                dense_uids.append(uid)
                dense_pats.append(p)
        if not dense_uids:
            return ("\n".join(str(uans[u]) for u in out_map) + "\n").encode("ascii")
        valid_uids = dense_uids
        valid_pats = dense_pats

    gc.disable()

    trans = bytearray(256)
    for idx, ch in enumerate(present):
        trans[ch] = idx
    trans = bytes(trans)

    mapped_text = text.translate(trans)
    mapped_pats = [p.translate(trans) for p in valid_pats]
    ac_counts = _ac_count(mapped_text, alpha, mapped_pats)
    for uid, c in zip(valid_uids, ac_counts):
        uans[uid] = c

    return ("\n".join(str(uans[u]) for u in out_map) + "\n").encode("ascii")


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if os.path.isdir(in_dir):
        for name in os.listdir(in_dir):
            if name.endswith(".in"):
                with open(os.path.join(in_dir, name), "rb") as f:
                    data = f.read()
                res = solve_bytes(data)
                os.makedirs(out_dir, exist_ok=True)
                with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
                    f.write(res)
                return
    sys.stdout.buffer.write(solve_bytes(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
