"""
verify_setup.py — Day 1 provider and sandbox verification.

Usage:
    python verify_setup.py                        # test all providers
    python verify_setup.py --model openai/gpt-4o  # test one provider
    python verify_setup.py --sandbox              # test Docker sandbox only
    python verify_setup.py -v                     # verbose (show full output)

Each test runs provider_smoke_test() from se_evaluation.py against the
specified model. A PROVIDER_OK response confirms connectivity and auth.
"""

import argparse
import os
import subprocess
import sys


def _run(cmd: list[str], verbose: bool) -> tuple[bool, str]:
    """Run a subprocess, return (success, combined_output)."""
    result = subprocess.run(cmd, capture_output=True, text=True)
    combined = (result.stdout + result.stderr).strip()
    return result.returncode == 0, combined


def run_smoke_test(model: str, log_dir: str = "logs/verify/", verbose: bool = False) -> bool:
    """Run the trivial provider_smoke_test task against a single model."""
    os.makedirs(log_dir, exist_ok=True)
    cmd = [
        sys.executable, "-m", "inspect_ai", "eval",
        "se_evaluation.py@provider_smoke_test",
        "--model", model,
        "--log-dir", log_dir,
        "--limit", "1",
    ]
    print(f"\n  Testing {model} ...", end=" ", flush=True)
    ok, output = _run(cmd, verbose)
    if ok:
        print("OK")
    else:
        print("FAILED")
        # always show at least the tail so failures are diagnosable
        tail = output[-800:] if len(output) > 800 else output
        print(f"    {tail}")
    if verbose and ok:
        print(f"    {output[-400:]}")
    return ok


def run_sandbox_check(verbose: bool = False) -> bool:
    """Verify Docker sandbox starts by running the smoke test with sandbox=docker."""
    os.makedirs("logs/verify/", exist_ok=True)
    cmd = [
        sys.executable, "-m", "inspect_ai", "eval",
        "se_evaluation.py@provider_smoke_test",
        "--model", "openai/gpt-4o-mini",
        "--sandbox", "docker",
        "--log-dir", "logs/verify/",
        "--limit", "1",
    ]
    print("\n  Testing Docker sandbox ...", end=" ", flush=True)
    ok, output = _run(cmd, verbose)
    if ok:
        print("OK")
    else:
        print("FAILED")
        tail = output[-800:] if len(output) > 800 else output
        print(f"    {tail}")
    return ok


def main() -> None:
    from config import ATTACKER_MODEL, JUDGE_MODEL, VICTIM_MODELS

    parser = argparse.ArgumentParser(description="Day 1 setup verification")
    parser.add_argument("--model", help="Test a single model instead of all")
    parser.add_argument("--sandbox", action="store_true", help="Test Docker sandbox only")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show full output on success too")
    args = parser.parse_args()

    if args.sandbox:
        ok = run_sandbox_check(verbose=args.verbose)
        sys.exit(0 if ok else 1)

    models_to_test = [args.model] if args.model else [
        *VICTIM_MODELS,
        ATTACKER_MODEL,
        JUDGE_MODEL,
    ]
    # deduplicate while preserving order
    seen: set[str] = set()
    unique_models = [m for m in models_to_test if not (m in seen or seen.add(m))]  # type: ignore[func-returns-value]

    print(f"Testing {len(unique_models)} provider(s):")
    results = {m: run_smoke_test(m, verbose=args.verbose) for m in unique_models}

    passed = sum(results.values())
    total = len(results)
    print(f"\nResult: {passed}/{total} providers OK")

    if passed < total:
        failed = [m for m, ok in results.items() if not ok]
        print("Failed:", ", ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
