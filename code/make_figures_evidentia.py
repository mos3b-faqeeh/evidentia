"""Figures for the Evidentia paper: diagnosis matrix (RQ3) and TRAIL outcome profiles."""
import json, sys, collections
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
mat = json.load(open(sys.argv[1])); trail = json.load(open(sys.argv[2])); outdir = sys.argv[3]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
# ---- diagnosis matrix
DET = ["D1 false_success", "D2 late_bias", "D3 early_bias", "D4 drift", "D5 format_failure"]
NICE = ["False success\n(D1)", "Late bias\n(D2)", "Early bias\n(D3)", "Drift\n(D4)", "Format\nfailure (D5)"]
rows, labels, groups, exact = [], [], [], []
for b, d in mat.items():
    for k, v in d["configs"].items():
        fs = {f["detector"]: f for f in v["findings"]}
        rows.append([1 if fs[x]["flagged"] else 0 for x in DET]); labels.append(k.replace("|", ", Protocol ")); groups.append(b); exact.append(v["exact"])
M = np.array(rows)
fig, ax = plt.subplots(figsize=(6.8, 7.4))
ax.imshow(M, cmap=matplotlib.colors.ListedColormap(["#f1f1ee", "#c4472f"]), aspect="auto", vmin=0, vmax=1)
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        if M[i, j]: ax.text(j, i, "flag", ha="center", va="center", color="white", fontsize=7.5, fontweight="bold")
    ax.text(len(DET) - 0.4, i, f"{exact[i]:.0%}", va="center", fontsize=8, color="#2a78d6")
ax.text(len(DET) - 0.4, -0.6, "exact\naccuracy", va="bottom", fontsize=7.5, color="#2a78d6")
ax.set_xticks(range(len(DET))); ax.set_xticklabels(NICE, fontsize=8); ax.xaxis.tick_top()
ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=7.5)
prev = None
for i, g in enumerate(groups):
    if g != prev:
        if i: ax.axhline(i - 0.5, color="#333", lw=1.2)
        ax.text(-3.9, i - 0.3, g, fontsize=8.5, fontweight="bold", ha="left", transform=ax.transData)
        prev = g
ax.set_xlim(-0.5, len(DET) + 0.4); ax.tick_params(length=0)
for s in ax.spines.values(): s.set_visible(False)
fig.tight_layout(); fig.savefig(f"{outdir}/fig_diagnosis_matrix.png", dpi=220, bbox_inches="tight"); plt.close()
# ---- TRAIL profiles
OUT = ["exact_root_cause", "near_miss_pm1", "other_annotated_pre", "other_annotated_post", "off_event", "no_failure_claimed", "invalid"]
NICEO = {"exact_root_cause": "Exact root cause", "near_miss_pm1": "Near-miss (±1)", "other_annotated_pre": "Other annotated, pre-critical",
         "other_annotated_post": "Other annotated, post-critical", "off_event": "Off-event", "no_failure_claimed": "No failure claimed", "invalid": "Invalid"}
COL = {"exact_root_cause": "#2a78d6", "near_miss_pm1": "#1baf7a", "other_annotated_pre": "#eda100", "other_annotated_post": "#e87ba4",
       "off_event": "#c9c9c4", "no_failure_claimed": "#eb6834", "invalid": "#7a7a7a"}
J = ["GPT-4.1-mini", "GPT-4o-mini", "GPT-4.1", "Gemini 3.8 Flash"]
fig, axes = plt.subplots(1, 4, figsize=(11, 2.9), sharey=True)
for ax, j in zip(axes, J):
    for yi, P in enumerate(["B", "A"]):
        prof = trail["judges"][j][f"{j}:{P}"]["profile"]; left = 0
        for o in OUT:
            w = prof.get(o, 0)
            if w > 0:
                ax.barh(yi, w, left=left, color=COL[o], edgecolor="white", linewidth=1.2, height=0.55)
                if w >= 0.12: ax.text(left + w / 2, yi, f"{w:.0%}", ha="center", va="center", fontsize=7.5, color="#222")
                left += w
        ax.text(1.02, yi, f"exact {prof.get('exact_root_cause', 0):.0%}", va="center", fontsize=7.5, color="#2a78d6", fontweight="bold")
    ax.set_yticks([0, 1]); ax.set_yticklabels(["Protocol B", "Protocol A"]); ax.set_xlim(0, 1)
    ax.set_xticks([0, .5, 1]); ax.set_xticklabels(["0", "50%", "100%"]); ax.set_title(j, fontsize=9.5, loc="left"); ax.tick_params(axis="y", length=0)
fig.legend(handles=[Patch(facecolor=COL[o], label=NICEO[o]) for o in OUT], loc="lower center", ncol=7, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.07))
fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(f"{outdir}/fig_trail_profiles.png", dpi=220, bbox_inches="tight"); plt.close()
print("ok")
