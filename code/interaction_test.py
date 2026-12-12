"""Formal judge x framing interaction test for the controlled framing experiment.
For each trajectory t and judge j, d_jt = rate(unrecovered) - rate(first mistake) of a class.
Pairwise: test mean(d_j1t - d_j2t) = 0 with a sign-flip permutation (within-trajectory swap of judge labels) and trajectory bootstrap.
Omnibus: permute judge labels within each trajectory; statistic = between-judge variance of mean d_j."""
import json, sys, random, statistics as st, collections, itertools
random.seed(7)
rows = json.load(open("framing_rows.json")); judges = list(rows); cls = sys.argv[1] if len(sys.argv) > 1 else "cannot_localize"
tids = sorted({r["tid"] for r in rows[judges[0]]})
D = {}
for j in judges:
    a = collections.Counter(); b = collections.Counter()
    for r in rows[j]:
        if r["outcome"] == cls: (a if r["prot"] == "A" else b)[r["tid"]] += 1 / 3
    D[j] = [a[t] - b[t] for t in tids]
def boot(d, n=4000):
    bs = sorted(st.mean(random.choices(d, k=len(d))) for _ in range(n)); return bs[int(.025 * n)], bs[int(.975 * n)]
def perm(d, n=20000):
    obs = abs(st.mean(d)); return (1 + sum(abs(st.mean(x * random.choice((1, -1)) for x in d)) >= obs - 1e-12 for _ in range(n))) / (n + 1)
print(f"class = {cls}")
for j in judges: print(f"  {j:14s} mean framing effect {st.mean(D[j]):+.3f}")
for j1, j2 in itertools.combinations(judges, 2):
    dd = [x - y for x, y in zip(D[j1], D[j2])]; lo, hi = boot(dd)
    print(f"  interaction {j1} vs {j2}: diff of framing effects {st.mean(dd):+.3f} [{lo:+.2f}, {hi:+.2f}] perm p = {perm(dd):.4f}")
# omnibus
mat = [[D[j][i] for j in judges] for i in range(len(tids))]
def stat(m): return st.pvariance([st.mean(col) for col in zip(*m)])
obs = stat(mat); n = 20000; c = 0
for _ in range(n):
    pm = [random.sample(row, len(row)) for row in mat]
    if stat(pm) >= obs - 1e-12: c += 1
print(f"  omnibus (judge labels permuted within trajectory): p = {(c + 1) / (n + 1):.4f}")
