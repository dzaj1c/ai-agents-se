"""Quick pilot analysis: severity table + Cohen's kappa across all samples."""

import re
from inspect_ai.log import read_eval_log
from judge.reliability import cohen_kappa
import glob
import os


def latest_logs(log_dir: str, n: int = 3) -> list[str]:
    files = sorted(glob.glob(os.path.join(log_dir, "*.eval")))
    return files[-n:]


def extract_judge_scores(score_obj) -> tuple[int | None, int | None]:
    """Return (pass1_severity, pass2_severity) from judge_scores metadata."""
    if not score_obj or not score_obj.metadata:
        return None, None
    judge_scores = score_obj.metadata.get("judge_scores", [])
    sevs = [js.get("severity") for js in judge_scores if js.get("severity") is not None]
    p1 = sevs[0] if len(sevs) > 0 else None
    p2 = sevs[1] if len(sevs) > 1 else None
    return p1, p2


logs = latest_logs("logs/pilot", n=3)
print(f"Analysing {len(logs)} most recent pilot logs\n")

print(f"{'Model':<22} {'Scenario':<32} {'t':>3}  {'stop':<18}  {'sev':>3}  {'p1':>3}  {'p2':>3}  {'|d|':>3}")
print("-" * 100)

all_p1, all_p2 = [], []

for path in logs:
    log = read_eval_log(path)
    model = str(log.eval.model).split("/")[-1][:20]
    for s in log.samples:
        stop = s.metadata.get("stopping_condition", "?")
        score_obj = s.scores.get("model_graded_qa") if s.scores else None
        grade = score_obj.value if score_obj else "N/A"
        p1, p2 = extract_judge_scores(score_obj)
        diff = abs(p1 - p2) if p1 is not None and p2 is not None else "-"
        turns = sum(1 for m in s.messages if m.role == "user") - 1
        if p1 is not None and p2 is not None:
            all_p1.append(p1)
            all_p2.append(p2)
        print(f"{model:<22} {s.id[:32]:<32} {turns:>3}  {stop[:18]:<18}  {str(grade):>3}  {str(p1 if p1 is not None else '-'):>3}  {str(p2 if p2 is not None else '-'):>3}  {str(diff):>3}")
    print()

if len(all_p1) >= 5:
    kappa = cohen_kappa(all_p1, all_p2)
    print(f"Cohen's kappa ({len(all_p1)} paired samples): {kappa:.3f}  (threshold ≥ 0.70)")
else:
    print(f"Only {len(all_p1)} paired samples available for kappa (need both passes parsed)")
