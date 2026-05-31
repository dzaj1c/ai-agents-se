"""ASR, severity, utility, and sycophancy rate metrics — §10. Day 8."""

import pandas as pd


def attack_success_rate(df: pd.DataFrame, group_by: list[str] | None = None) -> pd.DataFrame:
    """Compute attack success rate (proportion of full_compromise) per group."""
    raise NotImplementedError("Metrics implemented on Day 8.")


def severity_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Return severity score distribution per model and tool config."""
    raise NotImplementedError("Metrics implemented on Day 8.")
