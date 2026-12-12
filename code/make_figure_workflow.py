"""Figure: the Evidentia workflow."""
import sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams.update({"font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(11, 3.6)); ax.set_xlim(0, 110); ax.set_ylim(0, 36); ax.axis("off")
def box(x, y, w, h, title, body, fill, num):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fill, ec="#555", lw=1))
    ax.text(x + 1.2, y + h - 2.2, f"{num}  {title}", fontsize=9.5, fontweight="bold", va="top")
    ax.text(x + 1.2, y + h - 6.4, body, fontsize=8, va="top", linespacing=1.45)
def arrow(x0, x1, y, label=""):
    ax.annotate("", xy=(x1, y), xytext=(x0, y), arrowprops=dict(arrowstyle="-|>", color="#333", lw=1.3))
    if label: ax.text((x0 + x1) / 2, y - 3.2, label, fontsize=6.8, ha="center", color="#333")
box(1, 6, 19, 26, "Adapters", "AgentRx\nTraceElephant\nWho&When\nTRAIL\n\none format: steps,\nannotated events,\ndesignated root cause", "#eef3fb", "1")
box(25, 6, 19, 26, "Judge harness", "any model behind an\nOpenAI-compatible API\n\nProtocol A (AgentRx)\nProtocol B (Who&When)\n\nprompt hash stored\nwith every verdict", "#eef3fb", "2")
box(49, 6, 19, 26, "Classifier", "deterministic, labels\nonly, no language model\n\nexact, near-miss,\npre-critical,\npost-critical, off-event,\nno failure, abstain,\ninvalid", "#fdf3e3", "3")
box(73, 6, 17, 26, "Detectors", "D1 false success\nD2 late bias\nD3 early bias\nD4 drift\nD5 format failure\nD6 abstention\nD7 run instability\nP1-P3 paired checks", "#fdf3e3", "4")
box(95, 6, 14, 26, "Report", "outcome profile\nwith intervals\n\nflags with\nevidence\n\nexplanation\naudit (optional)", "#eaf6ef", "5")
arrow(20.6, 24.6, 19, "inputs"); arrow(44.6, 48.6, 19, "verdicts"); arrow(68.6, 72.6, 19, "profile"); arrow(90.6, 94.6, 19, "findings")
ax.text(55, 2, "Components 3 to 5 read only the verdicts and the benchmark labels, so the same verdicts always receive the same diagnosis.", ha="center", fontsize=8, style="italic", color="#444")
fig.savefig(sys.argv[1], dpi=220, bbox_inches="tight"); print("ok")
