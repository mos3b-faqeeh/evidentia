import json, collections, statistics as st, random, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

os.makedirs("figures", exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#9a9a9a", "axes.labelcolor": "#333", "xtick.color": "#555", "ytick.color": "#555"})
OUT = ["exact_root_cause", "near_miss_pm1", "other_annotated_pre", "other_annotated_post", "off_event", "no_failure_claimed"]
NICE = {"exact_root_cause": "Exact root cause", "near_miss_pm1": "Near-miss (±1)", "other_annotated_pre": "Other annotated, pre-critical",
        "other_annotated_post": "Other annotated, post-critical", "off_event": "Off-event", "no_failure_claimed": "No failure claimed"}
COL = {"exact_root_cause": "#2a78d6", "near_miss_pm1": "#1baf7a", "other_annotated_pre": "#eda100", "other_annotated_post": "#e87ba4",
       "off_event": "#c9c9c4", "no_failure_claimed": "#eb6834"}
J = [("GPT-4.1-mini", "analysis_rows_judge1.json"), ("GPT-4o-mini", "analysis_rows_judge2.json"), ("GPT-4.1", "analysis_rows_judge3.json")]
TE = [("GPT-4.1-mini", "te40_rows_gpt-4.1-mini.json"), ("GPT-4o-mini", "te40_rows_gpt-4o-mini.json")]

def profile(rows, prot):
    r = [x for x in rows if x["prot"] == prot]; n = len(r); c = collections.Counter(x["outcome"] for x in r)
    return {o: c[o] / n for o in OUT}, n

# ---------- Figure 1: outcome profiles, AgentRx, one panel per judge ----------
fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.2), sharey=True)
for ax, (name, f) in zip(axes, J):
    rows = json.load(open(f))
    for yi, prot in enumerate(["B", "A"]):
        p, n = profile(rows, prot); left = 0
        for o in OUT:
            w = p[o]
            if w > 0:
                ax.barh(yi, w, left=left, color=COL[o], edgecolor="white", linewidth=1.5, height=0.55)
                if w >= 0.07: ax.text(left + w / 2, yi, f"{w:.0%}", ha="center", va="center", fontsize=8, color="#222")
                left += w
        ax.text(1.01, yi, f"exact {p['exact_root_cause']:.0%}", va="center", fontsize=8, color="#2a78d6", fontweight="bold")
    ax.set_yticks([0, 1]); ax.set_yticklabels(["Protocol B\n(Who&When)", "Protocol A\n(AgentRx)"])
    ax.set_xlim(0, 1); ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"])
    ax.set_title(f"Judge: {name}", fontsize=10, loc="left"); ax.grid(axis="x", color="#eee"); ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
handles = [Patch(facecolor=COL[o], label=NICE[o]) for o in OUT]
fig.legend(handles=handles, loc="lower center", ncol=6, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.06))
fig.suptitle("Share of judgments in each outcome class : AgentRx Magentic-One (44 trajectories × 3 runs per protocol)", fontsize=10, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.04, 1, 0.95)); fig.savefig("figures/fig1_outcome_profiles.png", dpi=220, bbox_inches="tight"); plt.close()

# ---------- Figure B1: paired A−B differences with CIs, per outcome, per judge ----------
random.seed(1)
def paired(rows, o):
    tids = sorted({r["tid"] for r in rows}); k = len(rows) // len(tids) // 2
    ta = {t: 0 for t in tids}; tb = {t: 0 for t in tids}
    for r in rows:
        if r["outcome"] == o: (ta if r["prot"] == "A" else tb)[r["tid"]] += 1 / k
    d = [ta[t] - tb[t] for t in tids]; bs = sorted(st.mean(random.choices(d, k=len(d))) for _ in range(3000))
    return st.mean(d), bs[75], bs[2924]
fig, ax = plt.subplots(figsize=(7.5, 3.6))
ys = list(range(len(OUT)))[::-1]; off = {"GPT-4.1-mini": 0.22, "GPT-4o-mini": 0, "GPT-4.1": -0.22}; mk = {"GPT-4.1-mini": "o", "GPT-4o-mini": "s", "GPT-4.1": "D"}
for name, f in J:
    rows = json.load(open(f))
    for o, y in zip(OUT, ys):
        m, lo, hi = paired(rows, o)
        ax.plot([lo, hi], [y + off[name]] * 2, color="#777", lw=1.2, zorder=1)
        ax.scatter([m], [y + off[name]], marker=mk[name], s=34, color=COL[o], edgecolor="#333", linewidth=0.6, zorder=2, label=name if o == OUT[0] else None)
ax.axvline(0, color="#999", lw=1, ls="--"); ax.set_yticks(ys); ax.set_yticklabels([NICE[o] for o in OUT])
ax.set_xlabel("Paired per-trajectory difference, Protocol A − Protocol B  (95% trajectory-bootstrap CI)")
leg = ax.legend(frameon=False, fontsize=8, title="Judge (marker)", loc="lower right")
for h in leg.legend_handles: h.set_facecolor("#bbb")
ax.grid(axis="x", color="#eee"); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0)
ax.set_title("Where the protocols differ : AgentRx, 44 paired trajectories", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig("figures/fig2_paired_differences.png", dpi=220, bbox_inches="tight"); plt.close()

# ---------- Figure 2: scoring-rule sensitivity ----------
VIEWS = {"V1 exact": lambda o: o == "exact_root_cause", "V2 exact or ±1": lambda o: o in ("exact_root_cause", "near_miss_pm1"),
         "V3 any annotated": lambda o: o in ("exact_root_cause", "other_annotated_pre", "other_annotated_post"),
         "V4 annotated or ±1": lambda o: o in ("exact_root_cause", "other_annotated_pre", "other_annotated_post", "near_miss_pm1")}
fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.0), sharey=True)
for ax, (name, f) in zip(axes, J):
    rows = json.load(open(f)); tids = sorted({r["tid"] for r in rows}); per = {p: collections.defaultdict(list) for p in "AB"}
    for r in rows: per[r["prot"]][r["tid"]].append(r["outcome"])
    xs = list(range(len(VIEWS)))
    for prot, col, mkr in (("A", "#2a78d6", "o"), ("B", "#eb6834", "s")):
        vals = [st.mean(st.mean(rule(o) for o in per[prot][t]) for t in tids) for rule in VIEWS.values()]
        ax.plot(xs, vals, marker=mkr, color=col, lw=2, ms=6, label=f"Protocol {prot}")
        for x, v in zip(xs, vals): ax.text(x, v + (0.03 if prot == "A" else -0.055), f"{v:.0%}", ha="center", fontsize=7.5, color=col)
    ax.set_xticks(xs); ax.set_xticklabels(list(VIEWS), fontsize=8, rotation=12); ax.set_ylim(0, 0.75)
    ax.set_yticks([0, .25, .5, .75]); ax.set_yticklabels(["0", "25%", "50%", "75%"])
    ax.set_title(f"Judge: {name}", fontsize=10, loc="left"); ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True)
axes[0].set_ylabel("'Success' rate under the view"); axes[0].legend(frameon=False, fontsize=8, loc="upper left")
fig.suptitle("The same predictions scored four ways : which protocol looks better depends on the rule", fontsize=10, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig("figures/fig3_sensitivity.png", dpi=220, bbox_inches="tight"); plt.close()

# ---------- Figure B2: near-miss direction + signed distance ----------
fig, axes = plt.subplots(1, 2, figsize=(9, 3.0), gridspec_kw={"width_ratios": [1, 1.4]})
ax = axes[0]; labels = []; plus = []; minus = []
for name, f in J:
    rows = json.load(open(f)); nm = [r for r in rows if r["outcome"] == "near_miss_pm1"]
    labels.append(f"{name}\nAgentRx"); plus.append(sum(r["dist"] > 0 for r in nm)); minus.append(sum(r["dist"] < 0 for r in nm))
for name, f in TE:
    rows = json.load(open(f)); nm = [r for r in rows if r["outcome"] == "near_miss_pm1"]
    labels.append(f"{name}\nTraceElephant"); plus.append(sum(r["dist"] > 0 for r in nm)); minus.append(sum(r["dist"] < 0 for r in nm))
y = list(range(len(labels)))[::-1]
ax.barh(y, plus, color="#2a78d6", height=0.6, label="+1 (step after)"); ax.barh(y, [-m for m in minus], color="#eda100", height=0.6, label="−1 (step before)")
for yi, p, m in zip(y, plus, minus): ax.text(p + 0.8, yi, str(p), va="center", fontsize=8); ax.text(-m - 0.8, yi, str(m), va="center", ha="right", fontsize=8)
ax.axvline(0, color="#555", lw=1); ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=8); ax.set_xlabel("Near-miss count by direction")
ax.legend(frameon=False, fontsize=8, loc="lower right"); ax.tick_params(axis="y", length=0); ax.set_title("Near-misses: after vs before the annotated event", loc="left", fontsize=9.5)
ax = axes[1]
data = []; names = []
for name, f in J:
    rows = json.load(open(f))
    for prot in "AB":
        d = [r["dist"] for r in rows if r["prot"] == prot and r["dist"] is not None and r["outcome"] != "exact_root_cause"]
        data.append(d); names.append(f"{name} {prot}")
bp = ax.boxplot(data, vert=False, widths=0.55, patch_artist=True, showfliers=True, flierprops=dict(marker=".", ms=3, color="#999"), medianprops=dict(color="#222"))
for patch, nm_ in zip(bp["boxes"], names): patch.set_facecolor("#2a78d6" if nm_.endswith("A") else "#eb6834"); patch.set_alpha(0.55); patch.set_edgecolor("#555")
ax.axvline(0, color="#555", lw=1, ls="--"); ax.set_yticks(range(1, len(names) + 1)); ax.set_yticklabels(names, fontsize=8); ax.invert_yaxis()
ax.set_xlabel("Predicted step − designated root-cause step (non-exact judgments, AgentRx)"); ax.tick_params(axis="y", length=0)
ax.set_title("How far, and in which direction, misses land", loc="left", fontsize=9.5)
fig.tight_layout(); fig.savefig("figures/fig4_direction.png", dpi=220, bbox_inches="tight"); plt.close()

# ---------- Figure B4: rationale coding ----------
fig, ax = plt.subplots(figsize=(8, 3.0))
cats = [("consistent_correct", "Identifies root cause; final step matches", "#2a78d6"), ("dissociation_rc", "Identifies root cause; final step differs", "#eb6834"),
        ("consistent_other", "Identifies another event", "#1baf7a"), ("no_event", "No specific event", "#c9c9c4"), ("ambiguous", "Ambiguous / coders disagree", "#eeeeea")]
labels = []; y = 0; ys = []
for name, f in J:
    rows = json.load(open(f))
    for prot in "AB":
        r = [x for x in rows if x["prot"] == prot and x["rv"] != "n/a"]; n = len([x for x in rows if x["prot"] == prot]); c = collections.Counter(x["rv"] for x in r); left = 0
        for k, lab, col in cats:
            w = c[k] / n
            if w: ax.barh(y, w, left=left, color=col, edgecolor="white", linewidth=1.2, height=0.6);
            if w >= 0.08: ax.text(left + w / 2, y, f"{c[k]}", ha="center", va="center", fontsize=7.5, color="#222")
            left += w
        labels.append(f"{name}  ·  Protocol {prot}"); ys.append(y); y -= 1
ax.set_yticks(ys); ax.set_yticklabels(labels, fontsize=8); ax.set_xlim(0, 1); ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"])
ax.set_xlabel("Share of 132 judgments (remainder = no-failure / invalid, not coded)"); ax.tick_params(axis="y", length=0); ax.grid(axis="x", color="#eee"); ax.set_axisbelow(True)
ax.legend(handles=[Patch(facecolor=c, label=l) for _, l, c in cats], frameon=False, fontsize=7.5, loc="lower center", bbox_to_anchor=(0.5, -0.55), ncol=3)
ax.set_title("What the judge's explanation identifies : blinded two-coder consensus, AgentRx", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig("figures/fig5_rationales.png", dpi=220, bbox_inches="tight"); plt.close()

# ---------- Figure B5: TraceElephant profiles ----------
fig, axes = plt.subplots(1, 2, figsize=(8, 2.8), sharey=True)
for ax, (name, f) in zip(axes, TE):
    rows = json.load(open(f))
    for yi, prot in enumerate(["B", "A"]):
        p, n = profile(rows, prot); left = 0
        for o in OUT:
            w = p[o]
            if w > 0:
                ax.barh(yi, w, left=left, color=COL[o], edgecolor="white", linewidth=1.5, height=0.55)
                if w >= 0.07: ax.text(left + w / 2, yi, f"{round(w*40)}/40", ha="center", va="center", fontsize=7.5, color="#222")
                left += w
    ax.set_yticks([0, 1]); ax.set_yticklabels(["Protocol B", "Protocol A"]); ax.set_xlim(0, 1); ax.set_xticks([0, .5, 1]); ax.set_xticklabels(["0", "50%", "100%"])
    ax.set_title(f"Judge: {name}", fontsize=10, loc="left"); ax.grid(axis="x", color="#eee"); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0)
fig.legend(handles=[Patch(facecolor=COL[o], label=NICE[o]) for o in OUT if o not in ("other_annotated_pre", "other_annotated_post")], loc="lower center", ncol=4, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.08))
fig.suptitle("External check : TraceElephant (40 runs, 5 agent systems, one decisive-step label each, 1 run)", fontsize=10, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.04, 1, 0.93)); fig.savefig("figures/fig6_traceelephant.png", dpi=220, bbox_inches="tight"); plt.close()
print("figures written:", sorted(os.listdir("figures")))

# ---------- Figure 3: exact-hit rate by root-cause category and by failing agent ----------
L = json.load(open("magentic_derived_labels.json")); rc = {r["trajectory_id"]: r for r in L if r["derived"]["position"] == "root_cause"}
def normcat(c):
    c = c.lower()
    for k, v in [("adherence", "Instruction/plan adherence"), ("invent", "Invention of information"), ("misinterpret", "Misinterpretation of tool output"), ("intent plan", "Intent-plan misalignment"), ("intent-plan", "Intent-plan misalignment"), ("not supported", "Intent not supported"), ("guardrail", "Guardrails"), ("system", "System failure")]:
        if k in c: return v
    return c
cat_of = {t: normcat(rc[t]["benchmark"]["failure_category"]) for t in rc}; ag_of = {t: rc[t]["benchmark"]["failed_agent"].replace("Websurfer", "WebSurfer") for t in rc}
fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.2), gridspec_kw={"width_ratios": [1.6, 1]})
for ax, key, title in ((axes[0], cat_of, "By annotated root-cause category"), (axes[1], ag_of, "By agent that caused the root failure")):
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for name, f in J:
        rows = json.load(open(f)); per = collections.defaultdict(list)
        for r in rows: per[(r["tid"], r["prot"])].append(r["outcome"] == "exact_root_cause")
        for (t, prot), v in per.items(): agg[key[t]][prot].append(st.mean(v))
    cats = sorted(agg, key=lambda c: -len(agg[c]["A"])); cats = [c for c in cats if len(agg[c]["A"]) >= 3 * 2]
    y = list(range(len(cats)))[::-1]
    for prot, col, off in (("A", "#2a78d6", 0.18), ("B", "#eb6834", -0.18)):
        vals = [st.mean(agg[c][prot]) for c in cats]
        ax.barh([yy + off for yy in y], vals, height=0.34, color=col, label=f"Protocol {prot}")
        for yy, v in zip(y, vals): ax.text(v + 0.01, yy + off, f"{v:.0%}", va="center", fontsize=7.5, color="#333")
    ax.set_yticks(y); ax.set_yticklabels([f"{c}  (n={len(agg[c]['A'])//3})" for c in cats], fontsize=8); ax.set_xlim(0, 0.85)
    ax.set_xticks([0, .25, .5, .75]); ax.set_xticklabels(["0", "25%", "50%", "75%"]); ax.set_xlabel("Exact root-cause rate (per trajectory, pooled over 3 judges)")
    ax.set_title(title, loc="left", fontsize=9.5); ax.tick_params(axis="y", length=0); ax.grid(axis="x", color="#eee"); ax.set_axisbelow(True)
axes[0].legend(frameon=False, fontsize=8, loc="lower right")
fig.tight_layout(); fig.savefig("figures/fig7_by_category_agent.png", dpi=220, bbox_inches="tight"); plt.close()

# ---------- Figure B3: outcome vs trajectory length and number of annotated events ----------
steps = json.load(open("agentrx_steps_by_id.json")); nev = collections.Counter(r["trajectory_id"] for r in L)
def blen(t): n = steps[t]; return "≤20 steps" if n <= 20 else "21–50 steps" if n <= 50 else ">50 steps"
def bev(t): n = nev[t]; return "1 event" if n == 1 else "2–5 events" if n <= 5 else ">5 events"
fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.0), sharey=True)
for ax, bf, order, title in ((axes[0], blen, ["≤20 steps", "21–50 steps", ">50 steps"], "By trajectory length"), (axes[1], bev, ["1 event", "2–5 events", ">5 events"], "By number of annotated failures")):
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for name, f in J:
        rows = json.load(open(f)); per = collections.defaultdict(list)
        for r in rows: per[(r["tid"], r["prot"])].append(r["outcome"])
        for (t, prot), v in per.items():
            b = bf(t); agg[(b, prot)]["exact"].append(st.mean(o == "exact_root_cause" for o in v)); agg[(b, prot)]["off"].append(st.mean(o == "off_event" for o in v)); agg[(b, prot)]["nf"].append(st.mean(o == "no_failure_claimed" for o in v))
    x = list(range(len(order))); w = 0.13
    for i, (prot, m, col, lab) in enumerate((("A", "exact", "#2a78d6", "A: exact"), ("B", "exact", "#8fbbea", "B: exact"), ("A", "off", "#555", "A: off-event"), ("B", "off", "#bbb", "B: off-event"), ("A", "nf", "#eb6834", "A: no failure"))):
        vals = [st.mean(agg[(b, prot)][m]) for b in order]
        ax.bar([xx + (i - 2) * w for xx in x], vals, width=w, color=col, label=lab)
    ax.set_xticks(x); ax.set_xticklabels([f"{b}\n(n={len(agg[(b,'A')]['exact'])//3})" for b in order], fontsize=8); ax.set_ylim(0, 0.75)
    ax.set_yticks([0, .25, .5, .75]); ax.set_yticklabels(["0", "25%", "50%", "75%"]); ax.set_title(title, loc="left", fontsize=9.5); ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True)
axes[0].set_ylabel("Per-trajectory rate (pooled over 3 judges)"); axes[1].legend(frameon=False, fontsize=7.5, ncol=2, loc="upper right")
fig.tight_layout(); fig.savefig("figures/fig8_length_events.png", dpi=220, bbox_inches="tight"); plt.close()
print("fig7, fig8 written")
