"""Figure: outcome profiles on Who&When (184 trajectories), both judges, both protocols, split by subset."""
import json, collections
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#9a9a9a", "axes.labelcolor": "#333", "xtick.color": "#555", "ytick.color": "#555"})
OUT = ["exact_root_cause", "near_miss_pm1", "off_event", "no_failure_claimed", "invalid"]
NICE = {"exact_root_cause": "Exact mistake step", "near_miss_pm1": "Near-miss (±1)", "off_event": "Off-event", "no_failure_claimed": "No failure claimed", "invalid": "Invalid"}
COL = {"exact_root_cause": "#2a78d6", "near_miss_pm1": "#1baf7a", "off_event": "#c9c9c4", "no_failure_claimed": "#eb6834", "invalid": "#555555"}
lab = {l["trajectory_id"]: l for l in json.load(open("ww184_labels.json"))}
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for ax, (name, f) in zip(axes, [("GPT-4.1-mini", "ww184_rows_gpt-4.1-mini.json"), ("GPT-4o-mini", "ww184_rows_gpt-4o-mini.json")]):
    rows = json.load(open(f)); y = 0; ticks = []; labels = []
    for sub, short in (("Hand-Crafted", "hand-crafted (58)"), ("Algorithm-Generated", "algorithm-generated (126)")):
        for prot in "BA":
            R = [r for r in rows if r["prot"] == prot and lab[r["tid"]]["system"] == sub]; n = len(R); c = collections.Counter(r["outcome"] for r in R); left = 0
            for o in OUT:
                w = c[o] / n
                if w > 0:
                    ax.barh(y, w, left=left, color=COL[o], edgecolor="white", linewidth=1.5, height=0.6)
                    if w >= 0.08: ax.text(left + w / 2, y, f"{w:.0%}", ha="center", va="center", fontsize=7.5, color="#222")
                    left += w
            ticks.append(y); labels.append(f"Protocol {prot}\n{short}"); y += 1
        y += 0.4
    ax.set_yticks(ticks); ax.set_yticklabels(labels, fontsize=7.5); ax.set_xlim(0, 1); ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"])
    ax.set_title(f"Judge: {name}", fontsize=10, loc="left"); ax.grid(axis="x", color="#eee"); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0)
fig.legend(handles=[Patch(facecolor=COL[o], label=NICE[o]) for o in OUT], loc="lower center", ncol=5, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.05))
fig.suptitle("External check : Who&When (184 trajectories, one first-mistake label each, 1 run)", fontsize=10, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.05, 1, 0.93)); fig.savefig("figures/fig_whowhen.png", dpi=220, bbox_inches="tight"); print("ok")
