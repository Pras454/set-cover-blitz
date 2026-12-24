"""Exact minimum set cover, least CPU.

Reads one batch from /input/<id>.in, writes one answer per instance
to /output/<id>.out (minimum subsets, or -1 when uncoverable).

Search: branch and bound over uncovered-element bitmasks.
Bounds: LP-dual element weights from iterative scaling, a packing
bound (elements pairwise sharing no set), and a counting bound.
Branching picks the uncovered element contained in the fewest
sets; candidates go in decreasing dual-weight gain.  A greedy
cover seeds the incumbent and a memo table prunes revisits.
"""
import os
import sys

sys.setrecursionlimit(10000)
UNIT = 8192  # dual weights are integers scaled so a set sums to <= UNIT


def minimum_cover(universe, subsets):
    """Fewest subsets covering {0..universe-1}, or -1 if impossible."""
    everything = (1 << universe) - 1
    reachable = 0
    for bits in subsets:
        reachable |= bits
    if reachable != everything:
        return -1

    # A set contained in another can never help: keep maximal sets.
    members = [[] for _ in subsets]
    for pos, bits in enumerate(subsets):
        rest = bits
        while rest:
            low = rest & -rest
            members[pos].append(low.bit_length() - 1)
            rest ^= low
    ranked = sorted(range(len(subsets)),
                    key=lambda j: subsets[j].bit_count(), reverse=True)
    sets, rosters = [], []
    for j in ranked:
        if any(subsets[j] & ~kept == 0 for kept in sets):
            continue
        sets.append(subsets[j])
        rosters.append(members[j])
    if sets[0] == everything:
        return 1

    # Per-element index: sets containing it, and their union (conflicts).
    containing = [[] for _ in range(universe)]
    owner = [[] for _ in range(universe)]
    conflicts = [0] * universe
    for j, roster in enumerate(rosters):
        for e in roster:
            containing[e].append(sets[j])
            owner[e].append(j)
            conflicts[e] |= sets[j]
    degree = [len(c) for c in containing]
    widest = sets[0].bit_count()

    # Dual weights: scale element weights until every set sums to
    # about one; then weight(uncovered)/UNIT bounds sets still needed.
    weight = [1.0] * universe
    for _ in range(10):
        totals = [sum(map(weight.__getitem__, r)) for r in rosters]
        for e in range(universe):
            if owner[e]:
                weight[e] /= max(map(totals.__getitem__, owner[e]))
    totals = [sum(map(weight.__getitem__, r)) for r in rosters]
    peak = max(totals)
    scaled = [int(w * UNIT / peak) for w in weight]

    # Byte-slice tables make weight(mask) a handful of lookups.
    slices = []
    for base in range(0, universe, 8):
        table = [0] * 256
        for value in range(1, 256):
            low = value & -value
            e = base + low.bit_length() - 1
            table[value] = table[value ^ low] + (scaled[e] if e < universe else 0)
        slices.append(table)

    def mask_weight(mask):
        total = 0
        for table in slices:
            total += table[mask & 255]
            mask >>= 8
            if not mask:
                break
        return total

    # Greedy incumbent.
    left = everything
    incumbent = 0
    while left:
        left &= ~max(sets, key=lambda s: (s & left).bit_count())
        incumbent += 1

    visited = {}

    def search(left, taken, dual_left):
        nonlocal incumbent
        if not left:
            incumbent = min(incumbent, taken)
            return
        bound = -(-dual_left // UNIT)
        bound = max(bound, -(-left.bit_count() // widest))
        rest, packed = left, 0
        while rest:
            low = rest & -rest
            packed += 1
            rest &= ~conflicts[low.bit_length() - 1]
        bound = max(bound, packed)
        if taken + bound >= incumbent:
            return
        if visited.get(left, 1 << 30) <= taken:
            return
        visited[left] = taken
        # Branch on the rarest uncovered element.
        target, fewest, rest = -1, 1 << 30, left
        while rest:
            low = rest & -rest
            e = low.bit_length() - 1
            if degree[e] < fewest:
                target, fewest = e, degree[e]
                if fewest == 1:
                    break
            rest ^= low
        options = sorted(((mask_weight(s & left), s) for s in containing[target]),
                         reverse=True)
        for gain, chosen in options:
            if taken + 1 + -(-(dual_left - gain) // UNIT) < incumbent:
                search(left & ~chosen, taken + 1, dual_left - gain)
            if taken + bound >= incumbent:
                return

    search(everything, 0, mask_weight(everything))
    return incumbent


def answer_batch(raw):
    numbers = list(map(int, raw.split()))
    if not numbers:
        return ""
    cursor = 1
    answers = []
    for _ in range(numbers[0]):
        universe, count = numbers[cursor], numbers[cursor + 1]
        cursor += 2
        subsets = []
        for _ in range(count):
            size = numbers[cursor]
            cursor += 1
            bits = 0
            for e in numbers[cursor:cursor + size]:
                bits |= 1 << e
            cursor += size
            if bits:
                subsets.append(bits)
        answers.append(str(minimum_cover(universe, subsets)))
    return "\n".join(answers) + "\n"


def run():
    if os.path.isdir("/input"):
        names = [n for n in os.listdir("/input") if n.endswith(".in")]
        if names:
            os.makedirs("/output", exist_ok=True)
            for name in names:
                with open(os.path.join("/input", name), "rb") as fh:
                    payload = fh.read()
                with open(os.path.join("/output", name[:-3] + ".out"), "w") as fh:
                    fh.write(answer_batch(payload))
            return
    sys.stdout.write(answer_batch(sys.stdin.buffer.read()))


if __name__ == "__main__":
    run()
