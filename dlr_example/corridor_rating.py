"""
corridor_rating.py — the corridor rating from joint draws, and the bounds on it.

Created: 2026-12-11
Goal:
    A corridor is rated by its weakest span, and the weakest span moves with
    the weather. Given joint draws of ampacity at every span (n_draws x K),
    compute three numbers for a risk level p:

      corridor quantile   R_p     = q_p( min_k A_k )                 (what the paper reports)
      comonotone bound    R_como  = min_k q_p( A_k )                 (the "easy" statistic)
      Frechet lower bound R_low   = inf{ x : sum_k F_k(x) >= p }     (worst case for these margins)

    with R_low <= R_p <= R_como for every dependence structure.

Decisions and assumptions:
    # DECISION: empirical CDFs and quantiles from the draws; no smoothing.
    # VERIFIED: the bracket inequalities are asserted, so a violation raises
    #   instead of being reported (the research version does the same).

References:
    Frechet (1951); Hoeffding (1940); Nelsen (2006), An Introduction to Copulas, Sec. 2.5.

Modifications: (none)
"""
from __future__ import annotations

import numpy as np


def corridor_quantile(A, p=0.10):
    return float(np.quantile(np.min(A, axis=1), p))


def comonotone_bound(A, p=0.10):
    return float(np.min(np.quantile(A, p, axis=0)))


def frechet_lower(A, p=0.10):
    """Smallest x with sum_k F_k(x) >= p (empirical CDFs). Equivalent to the p-quantile
    of the corridor minimum when the spans' low tails are mutually exclusive."""
    A = np.sort(A, axis=0)
    n = A.shape[0]
    grid = np.unique(A)
    total = sum(np.searchsorted(A[:, k], grid, side="right") / n for k in range(A.shape[1]))
    return float(grid[np.searchsorted(total, p - 1e-12)])


def bracket(A, p=0.10):
    lo, mid, hi = frechet_lower(A, p), corridor_quantile(A, p), comonotone_bound(A, p)
    assert lo <= mid + 1e-9 and mid <= hi + 1e-9, (lo, mid, hi)
    return {"frechet_lower": lo, "corridor_quantile": mid, "comonotone": hi}


def gaussian_copula_draws(medians, spreads, rho, n=20_000, seed=0):
    """Illustrative only: lognormal span ampacities joined by an equicorrelated
    Gaussian copula with correlation rho (0 = independent, 1 = lockstep)."""
    rng = np.random.default_rng(seed)
    K = len(medians)
    rho = min(max(rho, 0.0), 1.0)
    common = rng.standard_normal((n, 1))
    own = rng.standard_normal((n, K))
    Z = np.sqrt(rho) * common + np.sqrt(1 - rho) * own
    return np.asarray(medians) * np.exp(np.asarray(spreads) * Z)
