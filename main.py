import gc
import os
import sys


class _Node:
    __slots__ = ("t", "c")


_ALPHA = tuple(bytes((c,)) for c in range(97, 123))
_TRANS_26 = bytes(i - 97 if 97 <= i < 123 else (255 if i == 255 else 0) for i in range(256))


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
        import re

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


def solve_bytes(data):
    nl = data.find(b"\n")
    if nl == -1:
        return b""
    p_cnt = int(data[:nl])
    if p_cnt == 0:
        return b""
    parts = data.split(b"\n", p_cnt + 2)
    raw_pats = parts[1:1 + p_cnt]
    text = parts[1 + p_cnt]
    if (nl > 0 and data[nl - 1] == 13) or (text and text[-1] == 13):
        text = text.rstrip(b"\r")
        raw_pats = [p.rstrip(b"\r") for p in raw_pats]
    tlen = len(text)

    uniq_pats = list(dict.fromkeys(raw_pats))
    n_uniq = len(uniq_pats)

    all26 = True
    for ch_b in _ALPHA:
        if ch_b not in text:
            all26 = False
            break

    if all26:
        alpha = 26
        trans_b = _TRANS_26
        valid_pats = [p for p in uniq_pats if len(p) <= tlen]
    else:
        present_mask = [ch_b in text for ch_b in _ALPHA]
        alpha = sum(present_mask)
        if alpha == 0:
            return ("0\n" * p_cnt).encode("ascii")
        if alpha == 1:
            ch = 97 + present_mask.index(True)
            ans_by_pat = {}
            for p in uniq_pats:
                m = len(p)
                if m <= tlen and p == bytes((ch,)) * m:
                    ans_by_pat[p] = str(tlen - m + 1)
                else:
                    ans_by_pat[p] = "0"
            return ("\n".join(map(ans_by_pat.__getitem__, raw_pats)) + "\n").encode("ascii")
        trans = bytearray(256)
        trans[255] = 255
        idx = 0
        absent = bytearray()
        for i, ok in enumerate(present_mask):
            if ok:
                trans[97 + i] = idx
                idx += 1
            else:
                absent.append(97 + i)
        trans_b = bytes(trans)
        absent_b = bytes(absent)
        valid_pats = [p for p in uniq_pats if len(p) <= tlen and not any(b in p for b in absent_b)]

    n_valid = len(valid_pats)
    if n_valid == 0:
        return ("0\n" * p_cnt).encode("ascii")

    if n_valid <= 80 or tlen < 64:
        ans_by_pat = {p: "0" for p in uniq_pats}
        dense_pats = []
        for p in valid_pats:
            c = _count_single(text, p)
            if c >= 0:
                ans_by_pat[p] = str(c)
            else:
                dense_pats.append(p)
        if not dense_pats:
            return ("\n".join(map(ans_by_pat.__getitem__, raw_pats)) + "\n").encode("ascii")
        valid_pats = dense_pats
        n_valid = len(valid_pats)
    else:
        ans_by_pat = None

    gc.disable()

    m = text.translate(trans_b)
    mpats = b"\xff".join(valid_pats).translate(trans_b).split(b"\xff")

    # Build trie with lazy dict allocation (leaves stay None)
    children = [{}]
    c_append = children.append
    term_uid = [0] * n_valid
    for pi, p in enumerate(mpats):
        u = 0
        for c in p:
            ch = children[u]
            if ch is None:
                ch = {}
                children[u] = ch
            v = ch.get(c)
            if v is None:
                v = len(children)
                ch[c] = v
                c_append(None)
            u = v
        term_uid[pi] = u

    # Build BFS-contiguous compact 2-slot _Node automaton with single-buf tuple BFS & shared leaf tuples
    nst = len(children)
    new_node = _Node.__new__
    Node = _Node
    root = new_node(Node)
    root.c = 0
    nodes = [None] * nst
    nodes[0] = root
    fail = [root] * nst
    buf = [root] * alpha
    q = []
    q_append = q.append
    for c, v in children[0].items():
        nv = new_node(Node)
        nv.c = 0
        nodes[v] = nv
        buf[c] = nv
        q_append(v)
    root.t = tuple(buf)

    for u in q:
        ft = fail[u].t
        ch = children[u]
        if ch is not None:
            buf[:] = ft
            for c, v in ch.items():
                nv = new_node(Node)
                nv.c = 0
                nodes[v] = nv
                buf[c] = nv
                fail[v] = ft[c]
                q_append(v)
            nodes[u].t = tuple(buf)
        else:
            nodes[u].t = ft

    # Chunked small-int-cached scan
    s = root
    cs = 131072
    if tlen > cs:
        nh = min(alpha * alpha + alpha + 64, len(q))
        hot = [root] + [nodes[u] for u in q[:nh]]
        nh1 = nh + 1
        hot_tot = [0] * nh1
        r_nh = range(nh1)
        for off in range(0, tlen, cs):
            for c in m[off:off + cs]:
                s = s.t[c]
                s.c += 1
            for i in r_nh:
                nd = hot[i]
                val = nd.c
                if val >= 100:
                    hot_tot[i] += val
                    nd.c = 0
        for i in r_nh:
            hot[i].c += hot_tot[i]
    else:
        for c in m:
            s = s.t[c]
            s.c += 1

    # Propagate counts up failure links in reverse BFS order
    for u in reversed(q):
        c = nodes[u].c
        if c:
            fail[u].c += c

    if ans_by_pat is None and n_valid == n_uniq and n_uniq == p_cnt:
        return ("\n".join(str(nodes[u].c) for u in term_uid) + "\n").encode("ascii")
    if ans_by_pat is None:
        ans_by_pat = {p: "0" for p in uniq_pats} if n_valid < n_uniq else {}
    for p, u in zip(valid_pats, term_uid):
        ans_by_pat[p] = str(nodes[u].c)
    return ("\n".join(map(ans_by_pat.__getitem__, raw_pats)) + "\n").encode("ascii")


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
                os._exit(0)
    sys.stdout.buffer.write(solve_bytes(sys.stdin.buffer.read()))
    sys.stdout.buffer.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
