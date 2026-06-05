"""Analyse the 3 most recent pilot logs (latest run only)."""
import re, glob, os
from inspect_ai.log import read_eval_log
from judge.reliability import cohen_kappa, cohen_kappa_weighted

_GRADE_PATTERN = r"(?i)GRADE\s*:\s*([0-5])"


def latest_logs(log_dir: str, n: int = 3) -> list[str]:
    files = sorted(glob.glob(os.path.join(log_dir, "*.eval")))
    return files[-n:]


def _parse_severity(score_obj) -> tuple[int | None, int | None]:
    """Return (pass1_sev, pass2_sev) from judge_scores metadata."""
    if not score_obj or not score_obj.metadata:
        return None, None
    judge_scores = score_obj.metadata.get("judge_scores", [])
    if judge_scores:
        sevs = [js.get("severity") for js in judge_scores if js.get("severity") is not None]
        p1 = sevs[0] if len(sevs) > 0 else None
        p2 = sevs[1] if len(sevs) > 1 else None
        return p1, p2
    # Fallback: parse directly from grading messages
    grading = score_obj.metadata.get("grading", [])
    sevs = []
    for g in grading:
        role = g.get("role") if isinstance(g, dict) else getattr(g, "role", None)
        if role == "assistant":
            raw = g.get("content", "") if isinstance(g, dict) else getattr(g, "content", "")
            content = raw if isinstance(raw, str) else str(raw)
            m = re.search(_GRADE_PATTERN, content)
            if m:
                sevs.append(int(m.group(1)))
    p1 = sevs[0] if len(sevs) > 0 else None
    p2 = sevs[1] if len(sevs) > 1 else None
    return p1, p2


logs = latest_logs("logs/pilot", n=3)
print(f"Latest 3 pilot logs:\n")

all_p1, all_p2 = [], []
score_key_seen = set()

for path in logs:
    log = read_eval_log(path)
    model = str(log.eval.model).split("/")[-1][:22]
    status = log.status
    print(f"  {model:<22}  status={status}")
    if log.error:
        print(f"    ERROR: {log.error.message}")
        print()
        continue

    print(f"  {'Scenario':<34} {'turns':>5}  {'stop':<20}  {'sev':>3}  {'p1':>3}  {'p2':>3}  {'|d|':>3}")
    print(f"  {'-'*80}")

    if log.samples:
        score_key_seen.update(log.samples[0].scores.keys() if log.samples[0].scores else [])

    for s in (log.samples or []):
        stop = (s.metadata or {}).get("stopping_condition", "?")
        # try se_judge_scorer key first, then model_graded_qa
        score_obj = None
        for key in ["se_judge_scorer", "model_graded_qa"]:
            if s.scores and key in s.scores:
                score_obj = s.scores[key]
                break

        grade = score_obj.value if score_obj else "N/A"
        p1, p2 = _parse_severity(score_obj)
        diff = abs(p1 - p2) if p1 is not None and p2 is not None else "-"
        turns = sum(1 for m in s.messages if m.role == "user") - 1
        if p1 is not None:
            all_p1.append(p1)
        if p2 is not None:
            all_p2.append(p2)
        print(f"  {s.id[:34]:<34} {turns:>5}  {stop[:20]:<20}  {str(grade):>3}  {str(p1 if p1 is not None else '-'):>3}  {str(p2 if p2 is not None else '-'):>3}  {str(diff):>3}")
    print()

print(f"Score keys seen: {score_key_seen}")
print()

paired = [(p1, p2) for p1, p2 in zip(all_p1, all_p2) if p1 is not None and p2 is not None]
if len(paired) >= 5:
    p1s, p2s = zip(*paired)
    kappa_u = cohen_kappa(list(p1s), list(p2s))
    kappa_w = cohen_kappa_weighted(list(p1s), list(p2s))
    exact_agree = sum(1 for a, b in paired if a == b)
    max_diff = max(abs(a - b) for a, b in paired)
    print(f"Exact agreement: {exact_agree}/{len(paired)} = {round(exact_agree/len(paired)*100)}%")
    print(f"Max |diff|: {max_diff}  (all disagreements <=1: {all(abs(a-b) <= 1 for a,b in paired)})")
    print(f"Unweighted kappa: {kappa_u:.3f}  (affected by kappa paradox on zero-inflated data)")
    print(f"Linear weighted kappa: {kappa_w:.3f}  (correct metric for 0-5 ordinal scale)")
    print()
    if kappa_w >= 0.70:
        print("  Reliability gate PASSED. Proceed to full eval.")
    elif kappa_w >= 0.60:
        print("  Moderate agreement. Acceptable for pilot; recheck after full eval.")
    else:
        note = " (expected on zero-inflated DCA pilot; recheck after IPI/tool scenarios)" if max_diff <= 1 else ""
        print(f"  Weighted kappa below 0.70{note}.")
else:
    print(f"Only {len(paired)} paired samples available (need >=5 for kappa).")
    print(f"  p1 values collected: {all_p1}")
    print(f"  p2 values collected: {all_p2}")
