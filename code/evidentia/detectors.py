"""Evidentia judge-failure detectors.

Each detector reads the outcome rows of one judge configuration (or of two configurations for the paired detectors) and
returns a finding: flagged or not, the statistic, its trajectory-bootstrap interval, and a one-line explanation.
Thresholds were fixed before the fault-injection study and the TRAIL runs and are not tuned (DEFAULTS).

Single-configuration detectors
  D1 false_success      the judge declares that a failed run did not fail
  D2 late_bias          misses fall after the designated root cause more often than a step drawn at random would
  D3 early_bias         ... before it more often than chance
  D4 drift              misses land on unannotated, non-adjacent steps more often than chance (the judge is no better
                        than a random pick at finding annotated failures when it misses)
  D5 format_failure     verdicts that cannot be parsed or name a step outside the run
  D6 abstention         the judge declines to localize
  D7 run_instability    the same input receives different outcome classes across runs (needs >= 2 runs)
Paired detectors (two configurations on the same trajectories: two protocols, two judges, two prompts)
  P1 profile_shift      some outcome class differs between the configurations (interval excludes zero)
  P2 hidden_by_accuracy a profile shift exists while exact-step accuracy does not differ (interval includes zero)
  P3 rule_fragility     the ranking of the two configurations changes sign across four common scoring rules
"""
import collections
import numpy as np
from .core import TrajBoot, per_traj_rate

DEFAULTS = dict(false_success_min=0.05, direction_margin=0.10, drift_margin=0.10, format_min=0.02, abstain_min=0.05,
                instability_max_same=0.5, shift_min=0.05, boot=2000)
MISS_ON_STEP = {"near_miss_pm1", "other_annotated_pre", "other_annotated_post", "off_event"}
RULES = {"exact": {"exact_root_cause"}, "exact_or_pm1": {"exact_root_cause", "near_miss_pm1"},
         "any_annotated": {"exact_root_cause", "other_annotated_pre", "other_annotated_post"},
         "annotated_or_pm1": {"exact_root_cause", "other_annotated_pre", "other_annotated_post", "near_miss_pm1"}}


def _random_expectations(labels_by, n_steps):
    """For each trajectory, the chance that a uniformly random wrong step (any step but the root cause) falls later than
    the root cause, earlier than it, or on an unannotated non-adjacent step."""
    exp = {}
    for t, evs in labels_by.items():
        n = n_steps.get(t)
        if not n or n < 2: continue
        rc = evs[0]["benchmark_root_cause_step"]; ann = {e["benchmark"]["step_number"] for e in evs}
        others = [s for s in range(1, n + 1) if s != rc]
        off = [s for s in others if s not in ann and all(abs(s - a) != 1 for a in ann)]
        exp[t] = {"later": sum(s > rc for s in others) / len(others), "earlier": sum(s < rc for s in others) / len(others),
                  "off": len(off) / len(others)}
    return exp


def _finding(name, flagged, stat, lo, hi, text):
    return {"detector": name, "flagged": bool(flagged), "value": round(stat, 3), "ci95": [round(lo, 3), round(hi, 3)], "explanation": text}


def single(rows, labels_by, cfg=None, tb=None):
    c = dict(DEFAULTS, **(cfg or {}))
    tids = sorted({r["tid"] for r in rows}); tb = tb or TrajBoot(tids, c["boot"])
    n_steps = {}
    for r in rows:
        if r.get("n_steps"): n_steps[r["tid"]] = r["n_steps"]
    exp = _random_expectations({t: labels_by[t] for t in tids}, n_steps)
    out = []
    m, lo, hi = tb.ci(per_traj_rate(rows, lambda r: r["outcome"] == "no_failure_claimed"))
    out.append(_finding("D1 false_success", m >= c["false_success_min"] and lo > 0, m, lo, hi,
                        f"declares 'no failure' on {m:.0%} of failed runs"))
    misses = [r for r in rows if r["outcome"] in MISS_ON_STEP and r["dist"] is not None and r["tid"] in exp]
    for key, name, sign in (("later", "D2 late_bias", 1), ("earlier", "D3 early_bias", -1)):
        g = collections.defaultdict(list)
        for r in misses: g[r["tid"]].append((1.0 if r["dist"] * sign > 0 else 0.0) - exp[r["tid"]][key])
        m, lo, hi = tb.ci({t: float(np.mean(v)) for t, v in g.items()}) if g else (0.0, 0.0, 0.0)
        out.append(_finding(name, m >= c["direction_margin"] and lo > 0, m, lo, hi,
                            f"misses fall {'after' if sign > 0 else 'before'} the root cause {m:+.0%} more often than a random wrong step"))
    g = collections.defaultdict(list)
    for r in misses: g[r["tid"]].append((1.0 if r["outcome"] == "off_event" else 0.0) - exp[r["tid"]]["off"])
    m, lo, hi = tb.ci({t: float(np.mean(v)) for t, v in g.items()}) if g else (0.0, 0.0, 0.0)
    out.append(_finding("D4 drift", m >= c["drift_margin"] and lo > 0, m, lo, hi,
                        f"misses land on unannotated steps {m:+.0%} more often than a random wrong step"))
    m, lo, hi = tb.ci(per_traj_rate(rows, lambda r: r["outcome"] == "invalid"))
    out.append(_finding("D5 format_failure", m >= c["format_min"] and lo > 0, m, lo, hi, f"{m:.0%} of verdicts unusable"))
    m, lo, hi = tb.ci(per_traj_rate(rows, lambda r: r["outcome"] == "cannot_localize"))
    out.append(_finding("D6 abstention", m >= c["abstain_min"] and lo > 0, m, lo, hi, f"declines to localize in {m:.0%}"))
    runs = collections.defaultdict(set); nruns = collections.Counter()
    for r in rows: runs[r["tid"]].add(r["outcome"]); nruns[r["tid"]] += 1
    multi = [t for t in tids if nruns[t] >= 2]
    if multi:
        m, lo, hi = tb.ci({t: float(len(runs[t]) == 1) for t in multi})
        out.append(_finding("D7 run_instability", m < c["instability_max_same"], m, lo, hi,
                            f"same outcome class in every run on {m:.0%} of trajectories"))
    return out


def paired(rows_a, rows_b, cfg=None, tb=None):
    c = dict(DEFAULTS, **(cfg or {}))
    tids = sorted({r["tid"] for r in rows_a} & {r["tid"] for r in rows_b}); tb = tb or TrajBoot(tids, c["boot"])
    shifts = {}
    for o in ["exact_root_cause", "near_miss_pm1", "other_annotated_pre", "other_annotated_post", "off_event", "no_failure_claimed", "cannot_localize", "invalid"]:
        a = per_traj_rate(rows_a, lambda r: r["outcome"] == o); b = per_traj_rate(rows_b, lambda r: r["outcome"] == o)
        shifts[o] = tb.ci({t: b[t] - a[t] for t in tids if t in a and t in b})
    sig = {o: v for o, v in shifts.items() if o != "exact_root_cause" and (v[1] > 0 or v[2] < 0) and abs(v[0]) >= c["shift_min"]}
    ex = shifts["exact_root_cause"]; exact_same = ex[1] <= 0 <= ex[2]
    out = [_finding("P1 profile_shift", bool(sig), max([abs(v[0]) for v in sig.values()], default=0.0), 0, 0,
                    "classes that differ: " + (", ".join(f"{o} {v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]" for o, v in sig.items()) or "none")),
           _finding("P2 hidden_by_accuracy", bool(sig) and exact_same, ex[0], ex[1], ex[2],
                    f"exact accuracy difference {ex[0]:+.2f} [{ex[1]:+.2f}, {ex[2]:+.2f}]" + (" while the profile differs" if sig else ""))]
    signs = {}
    for name, ok in RULES.items():
        a = per_traj_rate(rows_a, lambda r: r["outcome"] in ok); b = per_traj_rate(rows_b, lambda r: r["outcome"] in ok)
        signs[name] = np.sign(round(np.mean([b[t] - a[t] for t in tids if t in a and t in b]), 3))
    nz = {s for s in signs.values() if s != 0}
    out.append(_finding("P3 rule_fragility", len(nz) > 1, float(len(nz) > 1), 0, 0,
                        "sign of (second minus first) under " + ", ".join(f"{k}: {'+' if v > 0 else '-' if v < 0 else '0'}" for k, v in signs.items())))
    return out, shifts
