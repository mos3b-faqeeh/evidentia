"""Figure: fault-injection recall (share of synthetic judges flagged by the matching detector), by fault, strength and
benchmark. Every synthetic judge in a replicate has the same exact-step accuracy (25%)."""
import json, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import numpy as np
r = json.load(open(sys.argv[1])); out = sys.argv[2]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
faults = [("false_success", "False success (D1)"), ("late", "Late bias (D2)"), ("early", "Early bias (D3)"), ("drift", "Drift (D4)"), ("format", "Format failure (D5)")]
S = ["0.1", "0.25", "0.5"]; B = ["AgentRx", "TraceElephant", "Who&When", "TRAIL"]
rows, labels = [], []
for k, name in faults:
    for s in S: rows.append([r["recall"][k][s][b] for b in B]); labels.append(f"{name}, {int(float(s)*100)}% of misses")
M = np.array(rows)
fig, ax = plt.subplots(figsize=(6.6, 5.6))
ax.imshow(M, cmap="Blues", vmin=0, vmax=1, aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        ax.text(j, i, f"{M[i,j]:.0%}", ha="center", va="center", fontsize=8, color="white" if M[i, j] > 0.6 else "#222")
ax.set_xticks(range(len(B))); ax.set_xticklabels([f"{b}\n({r['design']['benchmarks'][b]} traj.)" for b in B])
ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=8)
for y in (2.5, 5.5, 8.5, 11.5): ax.axhline(y, color="white", lw=2)
ax.tick_params(length=0); ax.xaxis.tick_top()
for s in ax.spines.values(): s.set_visible(False)
fp = r["false_positive_rate"]
ax.set_xlabel("False-positive rate on control judges: " + ", ".join(f"{d.split()[0]} {v['controls']:.0%}" for d, v in fp.items()), fontsize=8)
fig.tight_layout(); fig.savefig(out, dpi=220, bbox_inches="tight"); print("ok")
