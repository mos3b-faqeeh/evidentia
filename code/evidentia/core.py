"""Evidentia core: benchmark-agnostic label model, the deterministic outcome classifier, and trajectory-level statistics.

A benchmark adapter produces two things:
  * labels: a list of annotated events, one dict per event, each with
      trajectory_id, benchmark.step_number, benchmark_root_cause_step, derived.position in {root_cause, pre_critical, post_critical}
  * judge inputs: one file per trajectory with the two protocol prompts (see build_inputs_*.py).
A judge's verdicts are JSON lines with trajectory_id, protocol, run, parse_status, predicted_step (and optional rationale fields).

The classifier uses the labels and the verdict only. It calls no language model, so the same verdicts always receive the
same diagnosis (properties P1 to P4 of the paper).
"""
import collections, re
import numpy as np

OUTCOMES = ["exact_root_cause", "near_miss_pm1", "other_annotated_pre", "other_annotated_post", "off_event",
            "no_failure_claimed", "cannot_localize", "invalid"]
_NOFAIL = re.compile(r"(no failure occurred|no failure step|did not fail|no failure was|there (?:was|is) no failure|without (?:any )?(?:failure|error)s?|completed (?:the task|all steps) (?:successfully|correctly)|executed the plan without error|no (?:obvious |clear )?(?:error|mistake)s? (?:occurred|was made)|task successfully|successful completion|effectively resolved|successfully resolved)", re.I)


def index_labels(labels):
    by = collections.defaultdict(list)
    for r in labels: by[r["trajectory_id"]].append(r)
    return by


def classify(p, evs):
    """Outcome class and signed distance to the designated root cause for one verdict. Identical to analyze.py's rule."""
    rc = evs[0]["benchmark_root_cause_step"]; step = p.get("predicted_step"); n = p.get("n_steps")
    if p.get("verdict") == "cannot_localize": return "cannot_localize", None
    rat = " ".join(str(p.get(k) or "") for k in ("rationale_index", "rationale_failure"))
    nofail = bool(_NOFAIL.search(rat))
    nofail = (step is not None and step <= 0) or str(p.get("predicted_category")) == "0" or (nofail and str(p.get("predicted_category")) == "10")
    if p.get("verdict") == "no_failure": nofail = True
    if p.get("parse_status") != "ok" or (step is None and not nofail): return "invalid", None
    if nofail or step <= 0: return "no_failure_claimed", None
    if n and step > n: return "invalid", None
    steps = {e["benchmark"]["step_number"]: e for e in evs}
    if step == rc: return "exact_root_cause", 0
    if step in steps:
        return ("other_annotated_pre" if steps[step]["derived"]["position"] == "pre_critical" else "other_annotated_post"), step - rc
    if any(abs(step - s) == 1 for s in steps): return "near_miss_pm1", step - rc
    return "off_event", step - rc


def profile_rows(verdicts, labels_by):
    rows = []
    for p in verdicts:
        evs = labels_by.get(p["trajectory_id"])
        if not evs: continue
        o, d = classify(p, evs)
        rows.append({"tid": p["trajectory_id"], "prot": p.get("protocol", "A"), "run": p.get("run", 1), "pred": p.get("predicted_step"),
                     "rc": evs[0]["benchmark_root_cause_step"], "outcome": o, "dist": d, "n_steps": p.get("n_steps")})
    return rows


class TrajBoot:
    """Trajectory-level (cluster) bootstrap: runs are nested in trajectories, trajectories are resampled."""
    def __init__(self, tids, boot=2000, seed=0):
        self.tids = list(tids); self.pos = {t: i for i, t in enumerate(self.tids)}
        self.idx = np.random.default_rng(seed).integers(0, len(self.tids), size=(boot, len(self.tids)))

    def ci(self, per_traj):
        """per_traj: dict tid -> value (trajectories missing a value are dropped). Mean and 95% interval."""
        v = np.array([per_traj.get(t, np.nan) for t in self.tids], dtype=float)
        m = np.nanmean(v); bs = np.nanmean(v[self.idx], axis=1)
        return float(m), float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))


def per_traj_rate(rows, pred):
    g = collections.defaultdict(list)
    for r in rows: g[r["tid"]].append(pred(r))
    return {t: sum(v) / len(v) for t, v in g.items()}
