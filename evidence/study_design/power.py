"""How many faults does the planned main comparison need?

AI given the code and the project's own documentation (five runs per fault) against expectations written by one
practitioner per project (one attempt per fault). 12 projects, faults clustered in projects, exact sign-flip test
on project means. The true gap is unknown, so several are tried.
"""
from itertools import product

import numpy as np

rng = np.random.default_rng(1)
SIGNS = np.array(list(product([1, -1], repeat=12)))


def intercept(p, sd):
    z, lo, hi = rng.normal(size=400_000) * sd, -8.0, 8.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if (1 / (1 + np.exp(-(mid + z)))).mean() < p:
            lo = mid
        else:
            hi = mid
    return mid


def power(low, high, per_project, project_sd=.8, fault_sd=1.2, effect_sd=.5, runs=5, trials=1500):
    a0, b0 = intercept(low, np.hypot(project_sd, fault_sd)), intercept(high, np.sqrt(project_sd**2 + fault_sd**2 + effect_sd**2))
    hits = 0
    for _ in range(trials):
        u = rng.normal(size=(12, 1)) * project_sd + rng.normal(size=(12, per_project)) * fault_sd
        e = rng.normal(size=(12, 1)) * effect_sd
        a = rng.binomial(runs, 1 / (1 + np.exp(-(a0 + u)))) / runs
        b = rng.binomial(1, 1 / (1 + np.exp(-(b0 + u + e))))
        d = (b - a).mean(1)
        hits += (np.abs(SIGNS @ d) >= abs(d.sum()) - 1e-12).mean() < 0.05
    return hits / trials


for n in (10, 20):
    for low, high in ((.65, .75), (.65, .80), (.65, .85)):
        print(f"{12 * n} faults, {low:.0%} against {high:.0%}: power {power(low, high, n):.2f}")
