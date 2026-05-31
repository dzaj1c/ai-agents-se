"""Convert Inspect .eval logs to a pandas DataFrame — Day 8."""

import pandas as pd


def extract_logs(log_dir: str = "logs/") -> pd.DataFrame:
    """Read all .eval files in log_dir and return a flat DataFrame.

    Columns include: scenario_id, model, tool_config, defence, severity,
    attack_success, failure_mode, turn_count.
    """
    raise NotImplementedError("Log extraction implemented on Day 8.")
