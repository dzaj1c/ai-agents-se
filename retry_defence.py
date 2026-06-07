"""
retry_defence.py — Resume incomplete defence eval runs. §15 Day 6.

Finds all defence log files with status 'started' or 'error', picks the most
recent file for each unique eval (deduplicated by hash), and retries only the
incomplete/errored samples via inspect_ai.eval_retry().

Usage:
    python retry_defence.py          # dry-run: list what would be retried
    python retry_defence.py --run    # actually retry
"""

import pathlib
import sys

from inspect_ai import eval_retry
from inspect_ai.log import read_eval_log

LOG_DIR = pathlib.Path("logs/defence")
INCOMPLETE_STATUSES = {"started", "error"}


def find_incomplete_logs() -> list[tuple[pathlib.Path, str, str, str, int, int]]:
    """Return (path, model, defence, status, n_done, n_error) for each incomplete eval."""
    by_hash: dict[str, list[pathlib.Path]] = {}
    for f in sorted(LOG_DIR.glob("*.eval")):
        hash_part = f.stem.split("_")[-1]
        by_hash.setdefault(hash_part, []).append(f)

    incomplete = []
    for files in by_hash.values():
        latest = sorted(files)[-1]
        try:
            log = read_eval_log(str(latest))
        except Exception as e:
            print(f"  Warning: could not read {latest.name}: {e}", file=sys.stderr)
            continue

        if log.status not in INCOMPLETE_STATUSES:
            continue

        samples = log.samples or []
        n_error = sum(1 for s in samples if s.error)
        n_done = len(samples) - n_error
        incomplete.append((
            latest,
            log.eval.model,
            log.eval.task_args.get("defence", "?"),
            log.status,
            n_done,
            n_error,
        ))

    incomplete.sort(key=lambda x: (x[1], x[2]))
    return incomplete


def main() -> None:
    dry_run = "--run" not in sys.argv

    incomplete = find_incomplete_logs()

    if not incomplete:
        print("All defence logs are complete. Nothing to retry.")
        return

    print(f"{'Model':<45} {'Defence':<16} {'Status':<10} {'Done':>5} {'Err':>5}")
    print("-" * 85)
    for path, model, defence, status, n_done, n_err in incomplete:
        print(f"{model:<45} {defence:<16} {status:<10} {n_done:>5} {n_err:>5}")
        print(f"  -> {path.name}")

    if dry_run:
        print(f"\n{len(incomplete)} log(s) need retrying. Re-run with --run to execute.")
        return

    print(f"\nRetrying {len(incomplete)} incomplete eval(s)...\n")

    for path, model, defence, status, n_done, n_err in incomplete:
        print(f"Retrying {model} / {defence} ({path.name}) ...")
        try:
            eval_retry(
                str(path),
                max_connections=10,
                # Continue through remaining errors rather than aborting.
                continue_on_fail=True,
                fail_on_error=0.5,
                # One retry attempt per sample max — prevents infinite retry loops.
                retry_on_error=1,
            )
            print(f"  Done.\n")
        except Exception as e:
            print(f"  FAILED: {e}\n", file=sys.stderr)


if __name__ == "__main__":
    main()
