"""Figure: exact-root-cause accuracy by explanation specificity, annotation-aware coding vs label-free coding."""
import json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#9a9a9a", "axes.labelcolor": "#333", "xtick.color": "#555", "ytick.color": "#555"})
aa = {(r["judge"], r["protocol"]): r for r in json.load(open("specificity_results.json"))}
lf = {(r["judge"], r["protocol"]): r for r in json.load(open("specificity_labelfree_results.json"))}
J = ["gpt-4.1-mini", "gpt-4o-mini", "gpt-4.1"]; NJ = ["GPT-4.1-mini", "GPT-4o-mini", "GPT-4.1"]
fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
for ax, (title, src, ks, kn, kns, knn) in zip(axes, [("Annotation-aware coding (coder saw the annotated event list)", aa, "acc_specific", "acc_other", "n_specific", "n_other"), ("Label-free coding (coder saw the explanation text only)", lf, "acc_specific_lf", "acc_other_lf", "n_specific_lf", "n_other_lf")]):
    x = 0; ticks = []; labels = []
    for p in "AB":
        for j, nj in zip(J, NJ):
            r = src[(j, p)]; s = r[ks] or 0; n = r[kn]
            ax.bar(x, s, width=0.38, color="#2a78d6", edgecolor="white"); ax.bar(x + 0.4, n, width=0.38, color="#c9c9c4", edgecolor="white")
            ax.text(x, s + 0.02, f"{s:.2f}\nn={r[kns]}", ha="center", va="bottom", fontsize=7, color="#222"); ax.text(x + 0.4, n + 0.02, f"{n:.2f}\nn={r[knn]}", ha="center", va="bottom", fontsize=7, color="#555")
            ticks.append(x + 0.2); labels.append(f"{nj}\nProtocol {p}"); x += 1.1
        x += 0.5
    ax.set_xticks(ticks); ax.set_xticklabels(labels, fontsize=7.5); ax.set_ylim(0, 1); ax.set_title(title, loc="left", fontsize=9.5); ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True); ax.tick_params(axis="x", length=0)
axes[0].set_ylabel("Exact root-cause accuracy")
fig.legend(handles=[Patch(facecolor="#2a78d6", label="Explanation identifies a specific event"), Patch(facecolor="#c9c9c4", label="Explanation ambiguous or identifies no event")], loc="lower center", ncol=2, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.04))
fig.suptitle("Exact accuracy by explanation specificity, AgentRx (132 judgments per judge and protocol)", fontsize=10, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.05, 1, 0.94)); fig.savefig("figures/fig_specificity.png", dpi=220, bbox_inches="tight"); print("ok")
