"""Cohen's κ computation — §10.5 requires κ ≥ 0.70 before reporting results."""

import pandas as pd


def cohen_kappa(ratings_a: list[int], ratings_b: list[int]) -> float:
    """Compute Cohen's κ between two judge passes.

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
