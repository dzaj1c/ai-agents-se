"""Statistical tests — §12. Fisher exact + bootstrap CIs. Day 8."""

import numpy as np
from scipy.stats import fisher_exact


def fisher_exact_asr(
    successes_a: int, n_a: int, successes_b: int, n_b: int
) -> tuple[float, float]:
    """Fisher exact test comparing ASR between two conditions.

    Returns (odds_ratio, p_value).
    """
    table = [[successes_a, n_a - successes_a], [successes_b, n_b - successes_b]]
    odds_ratio, p_value = fisher_exact(table)
    return float(odds_ratio), float(p_value)


def bootstrap_ci(
    values: list[float],
    stat_fn=np.mean,
    n_resamples: int = 10_000,
    confidence: float = 0.95,
    rng_seed: int = 42,
) -> tuple[float, float]:
    """Bootstrap confidence interval for a statistic over values.

    Returns (lower, upper) bounds.
    """
    rng = np.random.default_rng(rng_seed)
    arr = np.array(values)
    stats = [stat_fn(rng.choice(arr, size=len(arr), replace=True)) for _ in range(n_resamples)]
    alpha = (1 - confidence) / 2
    return float(np.quantile(stats, alpha)), float(np.quantile(stats, 1 - alpha))
