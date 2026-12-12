"""Figure 5: outcome profiles in the controlled framing experiment (one serialization, one schema, two framings)."""
import json, collections, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

os.makedirs("figures", exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#9a9a9a", "axes.labelcolor": "#333", "xtick.color": "#555", "ytick.color": "#555"})
OUT = ["exact_root_cause", "near_miss_pm1", "other_annotated_pre", "other_annotated_post", "off_event", "no_failure_claimed", "cannot_localize"]
NICE = {"exact_root_cause": "Exact root cause", "near_miss_pm1": "Near-miss (±1)", "other_annotated_pre": "Other annotated, pre-critical",
        "other_annotated_post": "Other annotated, post-critical", "off_event": "Off-event", "no_failure_claimed": "No failure claimed",
        "cannot_localize": "Cannot localize"}
COL = {"exact_root_cause": "#2a78d6", "near_miss_pm1": "#1baf7a", "other_annotated_pre": "#eda100", "other_annotated_post": "#e87ba4",
       "off_event": "#c9c9c4", "no_failure_claimed": "#eb6834", "cannot_localize": "#6f5fb8"}
rows = json.load(open("framing_rows.json"))
J = [("GPT-4.1-mini", "gpt-4.1-mini"), ("GPT-4o-mini", "gpt-4o-mini"), ("GPT-4.1", "gpt-4.1")]
fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.2), sharey=True)
for ax, (name, key) in zip(axes, J):
    rs = rows[key]
    for yi, prot in enumerate(["B", "A"]):
        r = [x for x in rs if x["prot"] == prot]; n = len(r); c = collections.Counter(x["outcome"] for x in r); left = 0
        for o in OUT:
            w = c[o] / n
            if w > 0:
                ax.barh(yi, w, left=left, color=COL[o], edgecolor="white", linewidth=1.5, height=0.55)
                if w >= 0.07: ax.text(left + w / 2, yi, f"{w:.0%}", ha="center", va="center", fontsize=8, color="#222")
                left += w
        ax.text(1.01, yi, f"exact {c['exact_root_cause']/n:.0%}", va="center", fontsize=8, color="#2a78d6", fontweight="bold")
    ax.set_yticks([0, 1]); ax.set_yticklabels(["“first mistake by\nresponsible agent”", "“first unrecovered\nfailure”"])
    ax.set_xlim(0, 1); ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"])
    ax.set_title(f"Judge: {name}", fontsize=10, loc="left"); ax.grid(axis="x", color="#eee"); ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
handles = [Patch(facecolor=COL[o], label=NICE[o]) for o in OUT]
fig.legend(handles=handles, loc="lower center", ncol=7, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, -0.06))
fig.suptitle("Controlled framing experiment: same input, same schema, one sentence changed (44 trajectories × 3 runs)", fontsize=10, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.04, 1, 0.95)); fig.savefig("figures/fig9_framing.png", dpi=220, bbox_inches="tight"); plt.close()
print("ok")
