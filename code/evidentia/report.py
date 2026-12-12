"""Evidentia diagnosis report.

Usage:
  python -m evidentia.report --labels LABELS.json --config NAME=VERDICTS.jsonl[,VERDICTS2.jsonl] [--config NAME2=...]
                             [--protocol A] [--out report.json] [--md report.md]
Each --config is one judge configuration (a judge under one protocol). With --protocol, only verdicts of that protocol
are read from the files. Every configuration gets its outcome profile and the single-configuration detectors; every
pair of configurations gets the paired detectors.
"""
import argparse, itertools, json, collections
from .core import index_labels, profile_rows, OUTCOMES, TrajBoot
from . import detectors


def load(spec, protocol=None):
    name, files = spec.split("=", 1); v = []
    for f in files.split(","):
        for l in open(f):
            if l.strip():
                p = json.loads(l)
                if protocol is None or p.get("protocol") == protocol or name.endswith(":" + str(p.get("protocol"))): v.append(p)
    if ":" in name:
        want = name.rsplit(":", 1)[1]; v = [p for p in v if str(p.get("protocol")) == want]
    return name, v


def diagnose(labels, configs, boot=2000):
    L = index_labels(labels); res = {"configs": {}, "pairs": []}; rows_of = {}
    for name, verdicts in configs:
        rows = profile_rows(verdicts, L); rows_of[name] = rows
        n = len(rows); c = collections.Counter(r["outcome"] for r in rows)
        tb = TrajBoot(sorted({r["tid"] for r in rows}), boot)
        res["configs"][name] = {"judgments": n, "trajectories": len({r["tid"] for r in rows}),
                                "profile": {o: round(c[o] / n, 3) for o in OUTCOMES if c[o]},
                                "exact_accuracy": round(c["exact_root_cause"] / n, 3),
                                "findings": detectors.single(rows, L, tb=tb)}
    for a, b in itertools.combinations(rows_of, 2):
        common = sorted({r["tid"] for r in rows_of[a]} & {r["tid"] for r in rows_of[b]})
        if not common: continue
        f, _ = detectors.paired(rows_of[a], rows_of[b], tb=TrajBoot(common, boot))
        res["pairs"].append({"first": a, "second": b, "findings": f})
    return res, rows_of


def to_markdown(res):
    out = ["# Evidentia diagnosis", ""]
    for name, c in res["configs"].items():
        out += [f"## {name}", f"{c['judgments']} judgments on {c['trajectories']} trajectories; exact-step accuracy {c['exact_accuracy']:.0%}", "",
                "Outcome profile: " + ", ".join(f"{k} {v:.0%}" for k, v in c["profile"].items()), ""]
        for f in c["findings"]:
            out.append(f"- {'FLAG' if f['flagged'] else 'ok  '} {f['detector']}: {f['explanation']} (95% CI {f['ci95'][0]:+.2f} to {f['ci95'][1]:+.2f})")
        out.append("")
    for p in res["pairs"]:
        out += [f"## {p['first']} vs {p['second']}"] + [f"- {'FLAG' if f['flagged'] else 'ok  '} {f['detector']}: {f['explanation']}" for f in p["findings"]] + [""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--labels", required=True); ap.add_argument("--config", action="append", required=True)
    ap.add_argument("--protocol", default=None); ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--out", default=None); ap.add_argument("--md", default=None)
    a = ap.parse_args()
    res, _ = diagnose(json.load(open(a.labels)), [load(s, a.protocol) for s in a.config], a.boot)
    md = to_markdown(res)
    if a.out: json.dump(res, open(a.out, "w"), indent=1)
    if a.md: open(a.md, "w").write(md)
    print(md)


if __name__ == "__main__":
    main()
