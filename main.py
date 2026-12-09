"""0/1 Knapsack Blitz: exact solver (Python 3.13, standard library only).

I/O contract (see RULES.txt): reads the single batch file /input/<id>.in and
writes the answers to /output/<id>.out. Standard input is closed and standard
output is not read. Input format: first line T, then per case a line with N
and W, then N lines of "weight value". Output: one line per case, the maximum
total value of a subset of items with total weight at most W.

Every case meets at least one of four bounds, so per case this picks the
cheapest exact method:
  * every usable item fits -> sum of their values;
  * n * (W + 1) <= 2,000,000 -> DP over capacities;
  * n * (total value + 1) <= 2,000,000 -> DP over values (min weight per value);
  * n <= 30 -> meet in the middle;
  * otherwise -> Pareto-frontier DP (unreachable under the stated bounds).
Items heavier than W and items of value 0 never change the answer and are
dropped first.
"""

import os
from bisect import bisect_right

INF = 1 << 62  # larger than any possible total weight (<= 20000 * 10**12)
CELL_LIMIT = 2_000_000


def dp_weight(items, W):
    """Max value with total weight <= W. items: list of (weight, value).
    Small capacities use an in-place reversed loop (no per-item allocation,
    fastest when W is tiny and n huge); larger ones use C-speed list
    comprehensions over shifted slices."""
    if W <= 256:
        dp = [0] * (W + 1)
        for w, v in items:
            for c in range(W, w - 1, -1):
                nv = dp[c - w] + v
                if nv > dp[c]:
                    dp[c] = nv
        return dp[W]
    dp = [0] * (W + 1)
    for w, v in items:
        prev = dp
        cand = [x + v for x in prev[:W + 1 - w]]
        dp = prev[:w] + [a if a >= b else b for a, b in zip(prev[w:], cand)]
    return dp[W]


def dp_value(items, W, total_value):
    """Min weight achieving each exact value; answer is the largest value
    whose min weight fits in W. Same small-size in-place loop / large-size
    list-comprehension split as dp_weight."""
    if total_value <= 256:
        dp = [INF] * (total_value + 1)
        dp[0] = 0
        for w, v in items:
            for cap in range(total_value, v - 1, -1):
                nw = dp[cap - v] + w
                if nw < dp[cap]:
                    dp[cap] = nw
    else:
        dp = [INF] * (total_value + 1)
        dp[0] = 0
        for w, v in items:
            prev = dp
            cand = [x + w for x in prev[:total_value + 1 - v]]
            dp = prev[:v] + [a if a <= b else b for a, b in zip(prev[v:], cand)]
    for val in range(total_value, -1, -1):
        if dp[val] <= W:
            return val
    return 0


def _subset_sums(items):
    sums = [(0, 0)]
    for w, v in items:
        sums += [(sw + w, sv + v) for sw, sv in sums]
    return sums


def mitm(items, W):
    """Meet in the middle: enumerate both halves, keep the right half's
    Pareto frontier (sorted by weight, strictly increasing value), then
    binary-search the best right complement for each left subset."""
    half = len(items) // 2
    right = [(w, v) for w, v in _subset_sums(items[half:]) if w <= W]
    right.sort()
    rw = []
    rv = []
    best = -1
    for w, v in right:
        if v > best:
            best = v
            rw.append(w)
            rv.append(v)
    ans = 0
    for w, v in _subset_sums(items[:half]):
        if w > W:
            continue
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            tot = v + rv[i]
            if tot > ans:
                ans = tot
    return ans


def frontier(items, W):
    """Pareto-frontier DP: keep the list of (weight, value) pairs no other
    pair beats, built item by item. Fallback only; the stated bounds make
    it unreachable."""
    pts = [(0, 0)]
    for w, v in items:
        new = [(pw + w, pv + v) for pw, pv in pts if pw + w <= W]
        merged = sorted(pts + new)
        pruned = []
        best = -1
        for pw, pv in merged:
            if pv > best:
                best = pv
                pruned.append((pw, pv))
        pts = pruned
    return pts[-1][1] if pts else 0


def solve_case(raw, W):
    items = [(w, v) for w, v in raw if w <= W and v > 0]
    n = len(items)
    if n == 0:
        return 0
    ws, vs = zip(*items)
    total_w = sum(ws)
    total_v = sum(vs)
    if total_w <= W:
        return total_v
    cost_w = n * (W + 1)
    cost_v = n * (total_v + 1)
    if cost_w <= cost_v and cost_w <= CELL_LIMIT:
        return dp_weight(items, W)
    if cost_v <= CELL_LIMIT:
        return dp_value(items, W, total_v)
    if cost_w <= CELL_LIMIT:
        return dp_weight(items, W)
    if n <= 30:
        return mitm(items, W)
    return frontier(items, W)


def main():
    names = [f for f in os.listdir("/input") if f.endswith(".in")]
    name = names[0]
    with open("/input/" + name, "rb") as fh:
        data = fh.read()
    nums = list(map(int, data.split()))
    pos = 0
    t = nums[pos]
    pos += 1
    out = []
    for _ in range(t):
        n = nums[pos]
        W = nums[pos + 1]
        pos += 2
        raw = list(zip(nums[pos:pos + 2 * n:2], nums[pos + 1:pos + 2 * n:2]))
        pos += 2 * n
        out.append(str(solve_case(raw, W)))
    os.makedirs("/output", exist_ok=True)
    with open("/output/" + name[:-3] + ".out", "wb") as fh:
        fh.write(("\n".join(out) + "\n").encode())


if __name__ == "__main__":
    main()
