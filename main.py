import os
import sys
sys.setrecursionlimit(10000)

SCALE = 8192


def solve_one(u_count, masks, elem_lists):
    full = (1 << u_count) - 1
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1
    # keep only maximal sets (a subset of another set is never better)
    order = sorted(range(len(masks)), key=lambda j: masks[j].bit_count(),
                   reverse=True)
    kept_masks = []
    kept_lists = []
    for j in order:
        m = masks[j]
        for k in kept_masks:
            if m & ~k == 0:
                break
        else:
            kept_masks.append(m)
            kept_lists.append(elem_lists[j])
    masks = kept_masks
    elem_lists = kept_lists
    if masks[0] == full:
        return 1
    elem_sets = [[] for _ in range(u_count)]
    elem_idx = [[] for _ in range(u_count)]
    conflict = [0] * u_count
    for j, (m, lst) in enumerate(zip(masks, elem_lists)):
        for e in lst:
            elem_sets[e].append(m)
            elem_idx[e].append(j)
            conflict[e] |= m
    elem_cnt = [len(s) for s in elem_sets]
    max_size = masks[0].bit_count()

    # Dual weights for the LP relaxation, by iterative scaling:
    # w_e >= 0 and every set's weight sum <= SCALE, so any cover of a
    # remaining mask needs at least ceil(weight(mask) / SCALE) more sets.
    w = [1.0] * u_count
    for _ in range(8):
        ssum = [sum(map(w.__getitem__, lst)) for lst in elem_lists]
        for e in range(u_count):
            es = elem_idx[e]
            if es:
                w[e] /= max(map(ssum.__getitem__, es))
    ssum = [sum(map(w.__getitem__, lst)) for lst in elem_lists]
    top = max(ssum)
    iw = [int(x * SCALE / top) for x in w]

    # byte tables for fast weight(mask)
    tables = []
    for shift in range(0, u_count, 8):
        tab = [0] * 256
        for v in range(1, 256):
            b = v & -v
            e = shift + b.bit_length() - 1
            tab[v] = tab[v ^ b] + (iw[e] if e < u_count else 0)
        tables.append(tab)

    def weight(mask):
        total = 0
        for tab in tables:
            total += tab[mask & 255]
            mask >>= 8
            if not mask:
                break
        return total

    # greedy upper bound
    uncovered = full
    best = 0
    while uncovered:
        pick = max(masks, key=lambda m: (m & uncovered).bit_count())
        uncovered &= ~pick
        best += 1

    memo = {}

    def dfs(uncovered, depth, wsum):
        nonlocal best
        if not uncovered:
            if depth < best:
                best = depth
            return
        lb = (wsum + SCALE - 1) // SCALE
        cnt = (uncovered.bit_count() + max_size - 1) // max_size
        if cnt > lb:
            lb = cnt
        # packing lower bound: elements no single set covers two of
        rest = uncovered
        pack = 0
        while rest:
            b = rest & -rest
            pack += 1
            rest &= ~conflict[b.bit_length() - 1]
        if pack > lb:
            lb = pack
        if depth + lb >= best:
            return
        seen = memo.get(uncovered)
        if seen is not None and seen <= depth:
            return
        memo[uncovered] = depth
        # branch on the uncovered element covered by fewest sets
        chosen = -1
        chosen_count = 10 ** 9
        rest = uncovered
        while rest:
            b = rest & -rest
            e = b.bit_length() - 1
            c = elem_cnt[e]
            if c < chosen_count:
                chosen_count = c
                chosen = e
                if c == 1:
                    break
            rest ^= b
        cands = [(weight(m & uncovered), m) for m in elem_sets[chosen]]
        cands.sort(reverse=True)
        for gain, m in cands:
            if depth + 1 + (wsum - gain + SCALE - 1) // SCALE < best:
                dfs(uncovered & ~m, depth + 1, wsum - gain)
            if depth + lb >= best:
                return

    dfs(full, 0, weight(full))
    return best


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    t = nums[0]
    i = 1
    out = []
    for _ in range(t):
        u_count, m_count = nums[i], nums[i + 1]
        i += 2
        masks = []
        elem_lists = []
        for _ in range(m_count):
            k = nums[i]
            i += 1
            mask = 0
            lst = []
            for _ in range(k):
                e = nums[i]
                i += 1
                if not (mask >> e) & 1:
                    mask |= 1 << e
                    lst.append(e)
            if mask:
                masks.append(mask)
                elem_lists.append(lst)
        out.append(str(solve_one(u_count, masks, elem_lists)))
    return "\n".join(out) + "\n"


def main():
    in_dir = "/input"
    out_dir = "/output"
    if os.path.isdir(in_dir):
        names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
        if names:
            os.makedirs(out_dir, exist_ok=True)
            for name in names:
                with open(os.path.join(in_dir, name), "rb") as fh:
                    data = fh.read()
                result = solve(data)
                with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
                    fh.write(result)
            return
    sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
