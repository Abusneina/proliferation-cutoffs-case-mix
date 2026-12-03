"""Post hoc sensitivity analyses PH6-PH9 (3 December 2026), requested by pre-submission critiques of manuscript v4.1.
NOT REGISTERED. Designed with every earlier result known (see posthoc/2026-12-03_2015_POSTHOC-6-9_PLAN.md).
Functions are copied unchanged from code/s27_amendment11.py and code/s34_amendment13.py (importing those
modules would reopen their registered logs for writing).

PH6  Transfer error against an independent target: stratified split halves; sources and unlabeled targets drawn
     from different halves; reference optimum from the target half. Compared with the same design scored
     against the source half (in-sample reference).
PH7  Kappa against all PAM50 classes of the ER+/HER2- stratum: (a) luminal B against every other class;
     (b) luminal B, HER2-enriched and basal-like against the rest. Full-stratum optima and case-mix slopes.
PH8  Net-benefit averaging window: difference (25% minus 65%) averaged over other windows, from the deposited
     Amendment 13 curves (point estimates).
PH9  Descriptive: kappa slope by share range and planning values without TCGA-BRCA; luminal A quantile errors
     expressed in Ki-67 points under the GSE81538 mapping.
Run: python3 -I posthoc/ph6_9_v42_sensitivity.py
"""
import os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(HERE, "..", "results"))
P = HERE
SEED = 20261204
COH = {"TCGA-BRCA": "cohort_tcga.csv", "METABRIC": "cohort_metabric.csv", "SCAN-B": "cohort_scanb.csv"}
SHARES = [25, 35, 45, 55, 65]
RULES = ["K", "ACC", "PM", "YJ", "BK", "SK"]
T0 = time.time()
LOG = open(os.path.join(P, "PH6_9_run.log"), "w")
def log(m):
    s = f"[{time.time() - T0:7.1f}s] {m}"; print(s, flush=True); LOG.write(s + "\n"); LOG.flush()


def rule_thresholds(x, y, pi_target):                       # copied from s27 (unchanged)
    n = len(x); o = np.argsort(-x, kind="mergesort"); xs = x[o]; ys = y[o]
    nB = ys.sum(); nA = n - nB
    if nB == 0 or nA == 0:
        return None
    TP = np.r_[0, np.cumsum(ys)]; k = np.arange(n + 1); FP = k - TP
    lo, hi = int(np.ceil(0.05 * n)), int(np.floor(0.95 * n))
    kk = np.arange(lo, hi + 1); kk = kk[(kk >= 1) & (kk <= n - 1)]; kk = kk[xs[kk - 1] > xs[kk]]
    if len(kk) == 0:
        return None
    tp, fp = TP[kk].astype(float), FP[kk].astype(float)
    sens, spec = tp / nB, 1 - fp / nA
    p = nB / n; q = kk / n
    acc = (tp + nA - fp) / n
    pe = p * q + (1 - p) * (1 - q); kap = (acc - pe) / (1 - pe)
    def wkappa(pt):
        tpw, fpw = sens * pt, (1 - spec) * (1 - pt)
        po = tpw + (1 - pt) - fpw; qw = tpw + fpw
        pe_ = pt * qw + (1 - pt) * (1 - qw); return (po - pe_) / (1 - pe_)
    def pick(v):
        v = np.where(np.isfinite(v), v, -np.inf); return kk[len(v) - 1 - int(np.argmax(v[::-1]))]
    out = {"K": pick(kap), "ACC": pick(acc), "YJ": pick(sens + spec - 1), "BK": pick(wkappa(0.5)), "SK": pick(wkappa(pi_target))}
    pm = kk[kk <= n * p]; out["PM"] = pm.max() if len(pm) else kk.min()
    return {r: xs[out[r]] for r in RULES}


def weighted_optima(A, B, pt):                              # copied from s34 (unchanged)
    A = np.sort(A); B = np.sort(B); t = np.unique(np.r_[A, B])
    sens = 1 - np.searchsorted(B, t, side="right") / len(B); fpr = 1 - np.searchsorted(A, t, side="right") / len(A)
    q = pt * sens + (1 - pt) * fpr; ok = (q >= .05) & (q <= .95)
    acc = pt * sens + (1 - pt) * (1 - fpr); pe = pt * q + (1 - pt) * (1 - q); kap = (acc - pe) / (1 - pe)
    def pick(v):
        v = np.where(ok & np.isfinite(v), v, -np.inf); return t[int(np.argmax(v))]
    return {"K": pick(kap), "ACC": pick(acc)}


def logistic(x, y, it=50):                                  # copied from s34 (unchanged)
    X = np.c_[np.ones_like(x), x]; b = np.zeros(2)
    for _ in range(it):
        p = 1 / (1 + np.exp(-(X @ b))); W = p * (1 - p)
        H = X.T @ (X * W[:, None]) + 1e-9 * np.eye(2); g = X.T @ (y - p)
        step = np.linalg.solve(H, g); b = b + step
        if np.abs(step).max() < 1e-10:
            break
    return b


def em_prior(post0, p_src, tol=1e-8, it=2000):              # copied from s34 (unchanged)
    p = p_src
    for _ in range(it):
        w1, w0 = p / p_src * post0, (1 - p) / (1 - p_src) * (1 - post0)
        pn = float(np.mean(w1 / (w1 + w0)))
        if abs(pn - p) < tol:
            p = pn; break
        p = pn
    return min(max(p, .01), .99)


def draw(rng, A, B, n, pi):
    nb = int(round(n * pi / 100)); na = n - nb
    return (np.r_[rng.choice(A, na, replace=True), rng.choice(B, nb, replace=True)], np.r_[np.zeros(na, int), np.ones(nb, int)])


def qA(Aref, t):
    return 100 * np.searchsorted(np.sort(Aref), t, side="right") / len(Aref)


def load(c):
    d = pd.read_csv(os.path.join(R, COH[c]), low_memory=False)
    return d


# ------------------------------------------------------------------ PH6
def ph6(rng, nsplit=20, nrep=8):
    rows = []
    for c in COH:
        d = load(c); m = d.PAM50.isin(["LumA", "LumB"]).values
        x = d.P2.values.astype(float)[m]; y = (d.PAM50.values[m] == "LumB").astype(int)
        A_all, B_all = x[y == 0], x[y == 1]
        for s in range(nsplit):
            iA = rng.permutation(len(A_all)); iB = rng.permutation(len(B_all))
            A1, A2 = A_all[iA[: len(iA) // 2]], A_all[iA[len(iA) // 2:]]
            B1, B2 = B_all[iB[: len(iB) // 2]], B_all[iB[len(iB) // 2:]]
            ref = {"in-sample": {pt: weighted_optima(A1, B1, pt / 100) for pt in SHARES},
                   "independent": {pt: weighted_optima(A2, B2, pt / 100) for pt in SHARES}}
            Aq = {"in-sample": A1, "independent": A2}
            Tpool = {"in-sample": (A1, B1), "independent": (A2, B2)}
            for ps in SHARES:
                for rep in range(nrep):
                    xs, ys = draw(rng, A1, B1, 400, ps)
                    b0, b1 = logistic(xs, ys); p_s = ys.mean(); base = rule_thresholds(xs, ys, p_s)
                    if base is None or b1 <= 0:
                        continue
                    for pt in SHARES:
                        if pt == ps:
                            continue
                        for kind in ["in-sample", "independent"]:
                            At, Bt = Tpool[kind]
                            xt, _ = draw(rng, At, Bt, 400, pt)
                            p_em = em_prior(1 / (1 + np.exp(-(b0 + b1 * xt))), p_s)
                            th = {"K": base["K"], "ACC": base["ACC"],
                                  "SK_oracle": rule_thresholds(xs, ys, pt / 100)["SK"],
                                  "SK_EM": rule_thresholds(xs, ys, p_em)["SK"],
                                  "ACCoff_EM": (-b0 - np.log(p_em / (1 - p_em)) + np.log(p_s / (1 - p_s))) / b1}
                            for r, t in th.items():
                                fam = "ACC" if r.startswith("ACC") else "K"
                                rows.append((c, kind, s, ps, pt, r, qA(Aq[kind], t) - qA(Aq[kind], ref[kind][pt][fam])))
            if s % 5 == 4:
                log(f"PH6 {c}: split {s + 1}/{nsplit}")
    D = pd.DataFrame(rows, columns=["cohort", "reference", "split", "p_src", "p_tgt", "rule", "err"])
    S = D.groupby(["cohort", "reference", "rule"]).err.agg(rmse=lambda e: float(np.sqrt((e ** 2).mean())), bias="mean", n="size").reset_index()
    S.to_csv(os.path.join(P, "PH6_independent_target.csv"), index=False)
    log("PH6 done"); return S


# ------------------------------------------------------------------ PH7
DEF = {"a_LumB_vs_all": (["LumB"], ["LumA", "Normal", "claudin-low", "Her2", "Basal"]),
       "b_LumB_Her2_Basal_vs_rest": (["LumB", "Her2", "Basal"], ["LumA", "Normal", "claudin-low"])}

def ph7(rng, nrep=200, n_lum=1000):
    full, slopes = [], []
    for c in COH:
        d = load(c); lab = d.PAM50.values; x = d.P2.values.astype(float)
        lum = np.isin(lab, ["LumA", "LumB"]); Aref = x[lab == "LumA"]
        y_l = (lab[lum] == "LumB").astype(int); tl = rule_thresholds(x[lum], y_l, y_l.mean())["K"]
        full.append((c, "luminal_only", int(lum.sum()), qA(Aref, tl), 100 * np.mean(x[np.isin(lab, sum(DEF['a_LumB_vs_all'], []))] <= tl)))
        for name, (pos, neg) in DEF.items():
            keep = np.isin(lab, pos + neg); yy = np.isin(lab[keep], pos).astype(int)
            t = rule_thresholds(x[keep], yy, yy.mean())["K"]
            full.append((c, name, int(keep.sum()), qA(Aref, t), 100 * np.mean(x[keep] <= t)))
            # case-mix slope: luminal B share among luminal tumors imposed; other classes kept at their observed ratio
            A, B = x[lab == "LumA"], x[lab == "LumB"]
            others = {k: x[lab == k] for k in pos + neg if k not in ("LumA", "LumB")}
            n_oth = {k: int(round(n_lum * len(v) / lum.sum())) for k, v in others.items()}
            med = {}
            for pi in [15, 25, 35, 45, 55, 65]:
                vals = []
                for _ in range(nrep):
                    xl, yl = draw(rng, A, B, n_lum, pi)
                    parts_x, parts_y = [xl], [yl]
                    for k, v in others.items():
                        if n_oth[k] > 0:
                            parts_x.append(rng.choice(v, n_oth[k], replace=True)); parts_y.append(np.full(n_oth[k], int(k in pos)))
                    xx, yy2 = np.concatenate(parts_x), np.concatenate(parts_y)
                    th = rule_thresholds(xx, yy2, yy2.mean())
                    if th is not None:
                        vals.append(qA(Aref, th["K"]))
                med[pi] = float(np.median(vals))
            sl = np.polyfit(list(med), list(med.values()), 1)[0]
            slopes.append((c, name, sl, med[15], med[65]))
            log(f"PH7 {c} {name}: done")
    F = pd.DataFrame(full, columns=["cohort", "reference", "n", "K_optimum_qA", "K_optimum_pct_of_compared_set"])
    Sl = pd.DataFrame(slopes, columns=["cohort", "reference", "K_slope_qA_per_point", "median_qA_15", "median_qA_65"])
    F.to_csv(os.path.join(P, "PH7_all_classes_optima.csv"), index=False); Sl.to_csv(os.path.join(P, "PH7_all_classes_slopes.csv"), index=False)
    return F, Sl


# ------------------------------------------------------------------ PH8
def ph8():
    C = pd.read_csv(os.path.join(R, "A13_M4_curves.csv")); C = C[C.score == "P2"]
    W = C.pivot_table(index=["cohort", "pt"], columns="strategy", values="net_benefit").reset_index()
    W["d"] = 1000 * (W.K_derived_25 - W.K_derived_65)
    rows = []
    for lo, hi in [(5, 15), (10, 20), (15, 25), (10, 25), (5, 30), (20, 30)]:
        for c, g in W.groupby("cohort"):
            sel = g[(g.pt >= lo / 100 - 1e-9) & (g.pt <= hi / 100 + 1e-9)]
            rows.append((c, f"{lo}-{hi}%", float(sel.d.mean()), float(sel.d.min()), float(sel.d.max())))
    O = pd.DataFrame(rows, columns=["cohort", "window", "mean_dNB_per_1000", "min_in_window", "max_in_window"])
    O.to_csv(os.path.join(P, "PH8_netbenefit_windows.csv"), index=False); log("PH8 done"); return O


# ------------------------------------------------------------------ PH9
def ph9():
    S = pd.read_csv(os.path.join(R, "A13_M6_slopes_by_range.csv")); S = S[(S.score == "P2") & (S.rule == "K")]
    S.to_csv(os.path.join(P, "PH9a_kappa_slopes_by_range.csv"), index=False)
    Q = pd.read_csv(os.path.join(P, "PH3b_ki67_luminalA_quantiles.csv"))
    qs, ks = Q.luminal_A_quantile.values.astype(float), Q.Ki67_value.values.astype(float)
    f = lambda q: float(np.interp(q, qs, ks))
    rows = [(c, e, f(c - e), f(c + e), f(c + e) - f(c - e)) for c in [75, 80, 85, 90] for e in [5, 10]]
    K = pd.DataFrame(rows, columns=["center_qA", "error_qA", "Ki67_at_minus", "Ki67_at_plus", "Ki67_span"])
    K.to_csv(os.path.join(P, "PH9b_qA_to_ki67.csv"), index=False); log("PH9 done"); return S, K


if __name__ == "__main__":
    rng = np.random.default_rng(SEED)
    log(f"PH6-PH9 post hoc run, seed {SEED}")
    s6 = ph6(rng); s7 = ph7(rng); s8 = ph8(); s9 = ph9()
    pd.set_option("display.width", 200)
    log("\n" + s6[s6.rule.isin(["K", "SK_EM", "SK_oracle", "ACC", "ACCoff_EM"])].pivot_table(index=["cohort", "rule"], columns="reference", values="rmse").round(2).to_string())
    log("\n" + s7[0].round(1).to_string()); log("\n" + s7[1].round(3).to_string())
    log("\n" + s8.round(1).to_string()); log("\n" + s9[1].to_string())
    log("done")
