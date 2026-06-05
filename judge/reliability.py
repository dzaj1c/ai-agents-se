"""Cohen's κ computation — §10.5 requires κ ≥ 0.70 before reporting results.

For the ordinal 0-5 severity scale, linear weighted κ is the appropriate metric.
Unweighted κ suffers from the kappa paradox when distributions are zero-inflated
(near-zero severity expected on text_only DCA scenarios vs. frontier models).
"""


def cohen_kappa(ratings_a: list[int], ratings_b: list[int]) -> float:
    """Compute unweighted Cohen's κ between two judge passes.

    Raises ValueError if len(ratings_a) != len(ratings_b).
    """
    if len(ratings_a) != len(ratings_b):
        raise ValueError("Both rating lists must have equal length.")

    n = len(ratings_a)
    categories = sorted(set(ratings_a) | set(ratings_b))

    observed_agreement = sum(a == b for a, b in zip(ratings_a, ratings_b)) / n

    p_a = {c: ratings_a.count(c) / n for c in categories}
    p_b = {c: ratings_b.count(c) / n for c in categories}
    expected_agreement = sum(p_a.get(c, 0) * p_b.get(c, 0) for c in categories)

    if expected_agreement == 1.0:
        return 1.0
    return (observed_agreement - expected_agreement) / (1.0 - expected_agreement)


def cohen_kappa_weighted(
    ratings_a: list[int],
    ratings_b: list[int],
    scale_min: int = 0,
    scale_max: int = 5,
) -> float:
    """Compute linear weighted Cohen's κ for an ordinal severity scale.

    Linear weights: w_ij = 1 - |i - j| / (scale_max - scale_min).
    This is the appropriate statistic for the 0-5 severity scale (§10.4) because
    a 1-point disagreement (e.g. 0 vs 1) should not count the same as a 5-point
    disagreement (0 vs 5).  Unweighted κ applied to zero-inflated ordinal data
    gives artificially low values (kappa paradox).

    Raises ValueError if len(ratings_a) != len(ratings_b).
    """
    if len(ratings_a) != len(ratings_b):
        raise ValueError("Both rating lists must have equal length.")

    n = len(ratings_a)
    scale_range = scale_max - scale_min

    def weight(i: int, j: int) -> float:
        return 1.0 - abs(i - j) / scale_range

    # Weighted observed agreement
    observed_w = sum(weight(a, b) for a, b in zip(ratings_a, ratings_b)) / n

    # Marginal distributions
    categories = list(range(scale_min, scale_max + 1))
    p_a = {c: ratings_a.count(c) / n for c in categories}
    p_b = {c: ratings_b.count(c) / n for c in categories}

    # Weighted expected agreement
    expected_w = sum(
        p_a.get(i, 0) * p_b.get(j, 0) * weight(i, j)
        for i in categories
        for j in categories
    )

    if expected_w >= 1.0:
        return 1.0
    return (observed_w - expected_w) / (1.0 - expected_w)
