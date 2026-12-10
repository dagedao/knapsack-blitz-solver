#!/usr/bin/env python3
"""Exact 0/1 knapsack solver for make.fun's "0/1 Knapsack Blitz" bounty.

Reads a batch of cases from /input/<id>.in and writes one answer line per
case to /output/<id>.out.  Python 3.13, standard library only.

Per case the solver picks, by a cheap cost model, the fastest exact method
the case's bounds admit:

  * every usable item fits            -> sum of values (O(n))
  * n * W small                        -> DP over capacities (list-comprehension
                                          0/1 DP, zip-based, O(n*W))
  * n * total_value small              -> DP over values (min-weight DP, O(n*V))
  * n <= 30 (36 at most)               -> meet in the middle (O(2^(n/2)))
  * anything else (cannot happen per
    the kit's guarantee)               -> Pareto-frontier DP fallback

Input format: first line T; per case a line "N W", then N lines "weight value".
Weights >= 1, values >= 0, 0 <= W <= 10^18.  Answers are exact integers.
"""

import os
import sys
from bisect import bisect_right

INF = 10 ** 30

# Soft feasibility caps for the two DP methods.  The kit guarantees every
# case meets at least one bound (n*W <= 2e6, n*V <= 2e6, n <= 30, or all fit),
# so a feasible method always exists below these caps.
DP_CAP = 2_500_000
MITM_MAX_N = 36


def dp_weight(ws, vs, W):
    """0/1 DP over capacities.  dp[c] = best value with capacity exactly c.

    The right-hand side list comprehension is fully evaluated against the
    old dp before the slice assignment, so each item is used at most once.
    """
    dp = [0] * (W + 1)
    for w, v in zip(ws, vs):
        dp[w:] = [x if x >= (t := y + v) else t
                  for x, y in zip(dp[w:], dp)]
    return dp[W]


def dp_value(ws, vs, W, tv):
    """0/1 DP over values.  dp[v] = min weight achieving value v."""
    dp = [INF] * (tv + 1)
    dp[0] = 0
    for w, v in zip(ws, vs):
        dp[v:] = [x if x <= (t := y + w) else t
                  for x, y in zip(dp[v:], dp)]
    i = tv
    while dp[i] > W:
        i -= 1
    return i


def _subsets(part):
    """All (weight, value) subset sums of part, built by iterative doubling."""
    res = [(0, 0)]
    for w, v in part:
        res += [(sw + w, sv + v) for sw, sv in res]
    return res


def meet_in_middle(items, W):
    """Meet in the middle: split, enumerate, prune the right half to its
    Pareto frontier (strictly increasing value with weight), then binary
    search the best partner for every left subset."""
    half = len(items) // 2
    left = _subsets(items[:half])
    right = _subsets(items[half:])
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
    for w, v in left:
        if w > W:
            continue
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            tot = v + rv[i]
            if tot > ans:
                ans = tot
    return ans


def frontier(items, W):
    """Pareto-frontier DP fallback: keep only (weight, value) pairs no other
    pair beats.  Always correct; used only if no bound above applies."""
    pts = [(0, 0)]
    for w, v in items:
        # Sort by weight ascending, value descending, so that for equal
        # weights the best value comes first and dominates the rest.
        merged = sorted(pts + [(pw + w, pv + v) for pw, pv in pts
                               if pw + w <= W],
                        key=lambda p: (p[0], -p[1]))
        pruned = []
        best = -1
        for pw, pv in merged:
            if pv > best:
                best = pv
                pruned.append((pw, pv))
        pts = pruned
    return pts[-1][1] if pts else 0


def solve_case(ws, vs, W, tw, tv):
    """ws/vs are the usable items (weight <= W, value > 0)."""
    n = len(ws)
    if n == 0:
        return 0
    if tw <= W:
        return tv
    # Rough cost model in Python-op units; pick the cheapest feasible method.
    cost_w = n * (W + 1)
    cost_v = n * (tv + 1)
    cost_m = 1 << (n // 2 + 3) if n <= MITM_MAX_N else None
    if cost_w <= DP_CAP and (cost_m is None or cost_w <= cost_m) \
            and cost_w <= cost_v:
        return dp_weight(ws, vs, W)
    if cost_v <= DP_CAP and (cost_m is None or cost_v <= cost_m):
        return dp_value(ws, vs, W, tv)
    if cost_m is not None:
        return meet_in_middle(list(zip(ws, vs)), W)
    if cost_w <= DP_CAP:
        return dp_weight(ws, vs, W)
    if cost_v <= DP_CAP:
        return dp_value(ws, vs, W, tv)
    return frontier(list(zip(ws, vs)), W)


def main(argv):
    if len(argv) > 1:
        in_path = argv[1]
        out_path = argv[2] if len(argv) > 2 else None
    else:
        names = [n for n in os.listdir('/input')
                 if os.path.isfile(os.path.join('/input', n))]
        in_path = os.path.join('/input', names[0])
        out_path = None
    if out_path is None:
        base = os.path.basename(in_path)
        if base.endswith('.in'):
            base = base[:-3] + '.out'
        else:
            base += '.out'
        out_path = os.path.join('/output', base)
        os.makedirs('/output', exist_ok=True)

    with open(in_path, 'rb') as f:
        nums = list(map(int, f.read().split()))

    p = 0
    t = nums[0]
    p = 1
    out = []
    for _ in range(t):
        n_in = nums[p]
        W = nums[p + 1]
        p += 2
        ws = []
        vs = []
        tw = 0
        tv = 0
        for _ in range(n_in):
            w = nums[p]
            v = nums[p + 1]
            p += 2
            if v and w <= W:
                ws.append(w)
                vs.append(v)
                tw += w
                tv += v
        out.append(str(solve_case(ws, vs, W, tw, tv)))

    with open(out_path, 'w') as f:
        f.write('\n'.join(out))
        f.write('\n')


if __name__ == '__main__':
    main(sys.argv)
