"""DTW rep comparison, ported from the original TrustPose prototype (Phase 6).

Port of rehab/scoring.py in d:/rehab1 (commit f887a5c): `resample`,
`dtw_distance` and `pick_reference` give the same results as the original,
which used fastdtw's exact `dtw` (tested against values saved from it in
tests/fixtures/dtw_original.json). Two additions for the research:

- `batch_dtw` runs many pairs at once in numpy, so no fastdtw is needed.
- An optional weight per point of the first curve: the distance becomes the
  weighted mean difference along the path, sum(w * |a - b|) / sum(w). With all
  weights 1 this is exactly the original (total / path length).
"""

import numpy as np

POINTS = 100  # every rep is resampled to this many points, as in the original


def resample(times, angles, points=POINTS):
    """Stretch or squeeze a rep to a fixed number of evenly spaced points."""
    return np.interp(np.linspace(times[0], times[-1], points), times, angles)


def batch_dtw(a, b, weights=None):
    """DTW distance for each pair of rows of a (N, n) and b (N, m).

    Same steps and tie order as fastdtw's exact dtw: each cell takes the
    cheapest of (up, left, diagonal), the first one on a tie. The distance is
    the path's total difference divided by its length (or weighted, see above).

    Cells are filled one anti-diagonal at a time (cell (i, j) only needs cells
    on the two diagonals before it), so each step is one vectorised operation.
    """
    a, b = np.atleast_2d(np.asarray(a, float)), np.atleast_2d(np.asarray(b, float))
    count, n = a.shape
    m = b.shape[1]
    w = np.ones_like(a) if weights is None else np.atleast_2d(np.asarray(weights, float))
    # Pairs on the last axis. Row i of a diagonal d pairs a[i - 1] with b[d - i - 1];
    # with b reversed, both are contiguous slices.
    a_t, w_t, b_rev = np.ascontiguousarray(a.T), np.ascontiguousarray(w.T), np.ascontiguousarray(b.T[::-1])
    # Three diagonals (d - 2, d - 1, d), each indexed by row i = 0..n.
    cost = [np.full((n + 1, count), np.inf) for _ in range(3)]
    path_weight = [np.zeros((n + 1, count)) for _ in range(3)]
    cost[0][0] = 0.0  # diagonal 0 holds only the start cell (0, 0)
    before, last, current = 0, 1, 2
    for d in range(2, n + m + 1):
        low, high = max(1, d - m), min(n, d - 1)
        rows = slice(low, high + 1)
        above = slice(low - 1, high)
        step = w_t[above] * np.abs(a_t[above] - b_rev[m - d + low: m - d + high + 1])
        best = cost[last][above] + step                    # up: (i - 1, j)
        best_weight = path_weight[last][above].copy()
        left = cost[last][rows] + step                     # left: (i, j - 1)
        take = left < best
        best[take] = left[take]
        best_weight[take] = path_weight[last][rows][take]
        diagonal = cost[before][above] + step              # diagonal: (i - 1, j - 1)
        take = diagonal < best
        best[take] = diagonal[take]
        best_weight[take] = path_weight[before][above][take]
        out = cost[current]
        out[low - 1] = np.inf  # boundary or an old value: never reachable here
        if high + 1 <= n:
            out[high + 1] = np.inf
        out[rows] = best
        path_weight[current][rows] = best_weight + w_t[above]
        before, last, current = last, current, before
    with np.errstate(invalid="ignore", divide="ignore"):
        return cost[last][n] / path_weight[last][n]


def dtw_distance(a, b):
    """Average difference in degrees between two curves after DTW lines them up."""
    return float(batch_dtw(np.asarray(a, float)[None], np.asarray(b, float)[None])[0])


def pick_reference(curves):
    """Index of the most typical curve: the one closest to all others."""
    totals = [sum(dtw_distance(a, b) for b in curves) for a in curves]
    return int(np.argmin(totals))
