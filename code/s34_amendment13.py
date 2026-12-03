"""s34_amendment13.py  Amendment 13: out-of-sample model test, correction without a reference test,
case mix against scoring variation, net benefit, two-threshold (grey-zone) design, planning tables.

Usage:
  python3 -I s34_amendment13.py <GSE81538_series_matrix.txt.gz> --dryrun   # labels permuted; code check
  python3 -I s34_amendment13.py <GSE81538_series_matrix.txt.gz>            # registered run
  python3 -I s34_amendment13.py <GSE81538_series_matrix.txt.gz> --selftest # synthetic data; code check

Inputs : results/cohort_*.csv; results/A11_derivations.csv.gz, A11_O1_slopes.csv, A11_O4_relabelling.csv
         (Amendment 11, deposited); GSE81538 series matrix (consensus Ki-67).
Outputs: results/A13_*.csv, A13_decision.json, A13_run.log (suffix _DRYRUN or _SELFTEST in test modes)
Rules, q_A scale and binormal fit: imported unchanged from s27_amendment11.py (SHA-256 checked).
"""
import os, sys, json, time, hashlib, importlib.util
import numpy as np, pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(HERE, "..", "results"))
DRY = "--dryrun" in sys.argv
SELF = "--selftest" in sys.argv
SUF = "_DRYRUN" if DRY else ("_SELFTEST" if SELF else "")
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
SEED = 20261203
COH = {"TCGA-BRCA": "cohort_tcga.csv", "METABRIC": "cohort_metabric.csv", "SCAN-B": "cohort_scanb.csv"}
SHARES = [25, 35, 45, 55, 65]              # published range of luminal B share (27.6-62.8%)
PIS = [15, 25, 35, 45, 55, 65]

# ---- import Amendment 11 functions unchanged, protecting its registered log (as s31)
S27 = os.path.join(HERE, "s27_amendment11.py")
assert hashlib.sha256(open(S27, "rb").read()).hexdigest().startswith("aa17d477f9c9bf4d"), "s27 changed"
REGLOG = os.path.join(R, "A11_run.log")
_saved = open(REGLOG, "rb").read()
_argv = sys.argv; sys.argv = [S27]
spec = importlib.util.spec_from_file_location("s27", S27); s27 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s27); sys.argv = _argv
s27.LOG.close(); open(REGLOG, "wb").write(_saved)
rule_thresholds, Target, binormal_fit, model_qA = s27.rule_thresholds, s27.Target, s27.binormal_fit, s27.model_qA

T0 = time.time()
LOG = open(os.path.join(R, f"A13_run{SUF}.log"), "w")
def log(m):
    s = f"[{time.time()-T0:7.1f}s] {m}"; print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

def out(name):
    stem, ext = name.split(".", 1)
    return os.path.join(R, f"A13_{stem}{SUF}.{ext}")


# ---------------------------------------------------------------- data
def synthetic(cname, rng):
    """Self-test data: luminal A N(0,1), luminal B N(1.6,1); known answers for every analysis."""
    n = {"TCGA-BRCA": 573, "METABRIC": 1397, "SCAN-B": 2425}[cname]
    pi = {"TCGA-BRCA": .26, "METABRIC": .39, "SCAN-B": .30}[cname]
    nb = int(n * pi); y = np.r_[np.zeros(n - nb, int), np.ones(nb, int)]
    x = np.r_[rng.normal(0, 1, n - nb), rng.normal(1.6, 1, nb)]
    d = pd.DataFrame(dict(P2=x, P1=x + rng.normal(0, .5, n), PAM50=np.where(y == 1, "LumB", "LumA")))
    d["TIME"] = rng.exponential(200 / (1 + y), n).clip(0.1, 150); d["EVENT"] = (rng.random(n) < .5).astype(int)
    d["SIZE"] = rng.choice([10, 30], n); return d


def load(cname, rng_perm):
    d = synthetic(cname, np.random.default_rng(7)) if SELF else pd.read_csv(os.path.join(R, COH[cname]), low_memory=False)
    m = d.PAM50.isin(["LumA", "LumB"]).values
    lab = d.PAM50.values[m].copy()
    if DRY:
        lab = rng_perm.permutation(lab)
    return d, m, (lab == "LumB").astype(int)


def draw(rng, A, B, n, pi):
    nb = int(round(n * pi / 100)); na = n - nb
    return (np.r_[rng.choice(A, na, replace=True), rng.choice(B, nb, replace=True)],
            np.r_[np.zeros(na, int), np.ones(nb, int)])


def weighted_optima(A, B, pt):
    """K and ACC optima of the full luminal set reweighted to luminal B share pt (exact reweighting).
    Candidate thresholds: observed values between the 5th and 95th percentiles of the reweighted mixture;
    ties go to the lowest threshold (as s27)."""
    A = np.sort(A); B = np.sort(B); t = np.unique(np.r_[A, B])
    sens = 1 - np.searchsorted(B, t, side="right") / len(B); fpr = 1 - np.searchsorted(A, t, side="right") / len(A)
    q = pt * sens + (1 - pt) * fpr
    ok = (q >= .05) & (q <= .95)
    acc = pt * sens + (1 - pt) * (1 - fpr)
    pe = pt * q + (1 - pt) * (1 - q); kap = (acc - pe) / (1 - pe)
    def pick(v):
        v = np.where(ok & np.isfinite(v), v, -np.inf); return t[int(np.argmax(v))]   # lowest t on ties
    return {"K": pick(kap), "ACC": pick(acc)}


def logistic(x, y, it=50):
    """Logistic regression of y on x (Newton-Raphson). Returns (b0, b1)."""
    X = np.c_[np.ones_like(x), x]; b = np.zeros(2)
    for _ in range(it):
        p = 1 / (1 + np.exp(-(X @ b))); W = p * (1 - p)
        H = X.T @ (X * W[:, None]) + 1e-9 * np.eye(2); g = X.T @ (y - p)
        step = np.linalg.solve(H, g); b = b + step
        if np.abs(step).max() < 1e-10:
            break
    return b


def em_prior(post0, p_src, tol=1e-8, it=2000):
    """Saerens et al. (2002) EM re-estimation of the class prior on unlabeled data."""
    p = p_src
    for _ in range(it):
        w1, w0 = p / p_src * post0, (1 - p) / (1 - p_src) * (1 - post0)
        pn = float(np.mean(w1 / (w1 + w0)))
        if abs(pn - p) < tol:
            p = pn; break
        p = pn
    return min(max(p, .01), .99)


def kappa_threshold(x, y, pt):
    return rule_thresholds(x, y, pt)


# ---------------------------------------------------------------- M1 leave-one-cohort-out binormal test
def m1(rng_perm):
    O1 = pd.read_csv(os.path.join(R, "A11_O1_slopes.csv"))
    D = pd.read_csv(os.path.join(R, "A11_derivations.csv.gz"))
    med = D[D.n == 1000].groupby(["cohort", "score", "rule", "pi"]).qA.median()
    rows = []
    for score in ["P2", "P1"]:
        T, pts = {}, {}
        for c in COH:
            d, m, y = load(c, rng_perm); x = d[score].values.astype(float)[m]
            T[c] = Target(x, y, d[score].values.astype(float))
            t = np.unique(T[c].L); fpr = 1 - T[c].F(T[c].A, t); tpr = 1 - T[c].F(T[c].B, t)
            k = (fpr >= .05) & (fpr <= .95) & (tpr >= .05) & (tpr <= .95)
            pts[c] = (norm.ppf(fpr[k]), norm.ppf(tpr[k]))
        own = {c: binormal_fit(T[c]) for c in COH}
        for h in COH:
            tr = [c for c in COH if c != h]
            X = np.r_[pts[tr[0]][0], pts[tr[1]][0]]; Y = np.r_[pts[tr[0]][1], pts[tr[1]][1]]
            b_pool, a_pool = np.polyfit(X, Y, 1)
            a_avg, b_avg = np.mean([own[c][0] for c in tr]), np.mean([own[c][1] for c in tr])
            for variant, (a, b) in {"pooled_points": (a_pool, b_pool), "mean_params": (a_avg, b_avg),
                                    "own_cohort_in_sample": own[h]}.items():
                pred = {pi: model_qA(a, b, pi / 100) for pi in PIS}
                for r in ["K", "ACC"]:
                    yv = np.array([pred[pi][r] for pi in PIS]); slope = np.polyfit(PIS, yv, 1)[0]
                    obs = O1[(O1.cohort == h) & (O1.score == score) & (O1.rule == r)].slope_qA_per_point
                    obs = float(obs.iloc[0]) if len(obs) and not (DRY or SELF) else np.nan
                    loc = np.array([med.get((h, score, r, pi), np.nan) for pi in PIS]) if not (DRY or SELF) else np.full(len(PIS), np.nan)
                    rows.append(dict(score=score, held_out=h, variant=variant, a=a, b=b, rule=r,
                                     slope_pred=slope, slope_resampled=obs, abs_diff=abs(slope - obs),
                                     loc_rmse=float(np.sqrt(np.nanmean((yv - loc) ** 2))) if np.isfinite(loc).any() else np.nan))
        log(f"M1 {score}: done")
    M = pd.DataFrame(rows); M.to_csv(out("M1_loco.csv"), index=False)
    crit = M[(M.score == "P2") & (M.variant == "pooled_points")]
    met = bool((crit.abs_diff <= 0.10).all()) if crit.abs_diff.notna().all() else None
    log(f"M1 criterion (P2, pooled points, K and ACC, |pred - resampled| <= 0.10 in every held-out cohort): {met}")
    return dict(m1_criterion_met=met)


# ---------------------------------------------------------------- M2 correction without a reference test
def m2(rng, rng_perm, nrep):
    rows, pest = [], []
    for c in COH:
        d, m, y = load(c, rng_perm)
        for score in ["P2", "P1"]:
            x = d[score].values.astype(float)[m]; T = Target(x, y, d[score].values.astype(float))
            A, B = x[y == 0], x[y == 1]
            ref = {pt: weighted_optima(A, B, pt / 100) for pt in SHARES}
            for ps in SHARES:
                for rep in range(nrep):
                    xs, ys = draw(rng, A, B, 400, ps)
                    b0, b1 = logistic(xs, ys); p_s = ys.mean()
                    base = rule_thresholds(xs, ys, p_s)
                    if base is None or b1 <= 0:
                        continue
                    o = np.argsort(xs); tK = base["K"]
                    tpr_s = np.mean(xs[ys == 1] > tK); fpr_s = np.mean(xs[ys == 0] > tK)
                    for pt in SHARES:
                        for nt in [400, 150]:
                            xt, _ = draw(rng, A, B, nt, pt)              # labels discarded
                            post0 = 1 / (1 + np.exp(-(b0 + b1 * xt)))
                            p_em = em_prior(post0, p_s)
                            qt = np.mean(xt > tK)
                            p_ac = min(max((qt - fpr_s) / (tpr_s - fpr_s), .05), .95) if tpr_s > fpr_s else np.nan
                            pest.append((c, score, ps, pt, nt, rep, p_em, p_ac))
                            est = {"oracle": pt / 100, "EM": p_em, "AC": p_ac}
                            th = {"K": base["K"], "ACC": base["ACC"]}
                            for k_, pv in est.items():
                                if np.isfinite(pv):
                                    th[f"SK_{k_}"] = rule_thresholds(xs, ys, pv)["SK"]
                                    th[f"ACCoff_{k_}"] = (-b0 - np.log(pv / (1 - pv)) + np.log(p_s / (1 - p_s))) / b1
                            for r, t in th.items():
                                fam = "ACC" if r.startswith("ACC") else "K"
                                rows.append((c, score, ps, pt, nt, rep, r, T.qA(t) - T.qA(ref[pt][fam])))
            log(f"M2 {c} {score}: done")
    D = pd.DataFrame(rows, columns=["cohort", "score", "p_src", "p_tgt", "n_tgt", "rep", "rule", "err"])
    P = pd.DataFrame(pest, columns=["cohort", "score", "p_src", "p_tgt", "n_tgt", "rep", "p_em", "p_ac"])
    D.to_csv(out("M2_derivations.csv.gz"), index=False); P.to_csv(out("M2_prevalence_estimates.csv.gz"), index=False)
    S = (D.assign(shifted=D.p_src != D.p_tgt).groupby(["cohort", "score", "n_tgt", "shifted", "rule"]).err
         .agg(rmse=lambda e: float(np.sqrt((e ** 2).mean())), bias="mean").reset_index())
    S.to_csv(out("M2_summary.csv"), index=False)
    PE = (P.assign(e_em=100 * P.p_em - P.p_tgt, e_ac=100 * P.p_ac - P.p_tgt)
          .groupby(["cohort", "score", "n_tgt"])[["e_em", "e_ac"]]
          .agg(lambda e: float(np.sqrt(np.nanmean(e ** 2)))).reset_index())
    PE.to_csv(out("M2_prevalence_error.csv"), index=False)
    k = S[(S.score == "P2") & (S.n_tgt == 400) & S.shifted].set_index(["cohort", "rule"]).rmse
    em_ok = bool(all(k[(c, "SK_EM")] < k[(c, "K")] for c in COH))
    off_ok = bool(all(k[(c, "ACCoff_EM")] < k[(c, "ACC")] for c in COH))
    log(f"M2 criterion: SK_EM below K in all cohorts: {em_ok}; ACCoff_EM below ACC in all cohorts: {off_ok}")
    return dict(m2_sk_em_better_than_k=em_ok, m2_accoffset_em_better_than_acc=off_ok)


def m2b(rng, rng_perm, nrep):
    """Natural subgroups of SCAN-B (Amendment 12 primary split: tumor size <= 20 versus > 20 mm)."""
    d, m, y = load("SCAN-B", rng_perm)
    L = d[m].copy(); L["y"] = y
    g1, g2 = (L.SIZE <= 20).values, (L.SIZE > 20).values
    rows = []
    for score in ["P2", "P1"]:
        for direction, (gd, gt) in {"small_to_large": (g1, g2), "large_to_small": (g2, g1)}.items():
            xd, yd = L[score].values[gd].astype(float), L.y.values[gd]
            xt, yt = L[score].values[gt].astype(float), L.y.values[gt]
            T = Target(xt, yt, xt); refK = rule_thresholds(xt, yt, T.pi)["K"]
            for rep in range(nrep):
                i = rng.integers(0, len(xd), min(400, len(xd))); xs, ys = xd[i], yd[i]
                b0, b1 = logistic(xs, ys); p_s = ys.mean()
                base = rule_thresholds(xs, ys, p_s)
                if base is None or b1 <= 0:
                    continue
                p_em = em_prior(1 / (1 + np.exp(-(b0 + b1 * xt))), p_s)
                th = {"K": base["K"], "SK_oracle": rule_thresholds(xs, ys, T.pi)["SK"],
                      "SK_EM": rule_thresholds(xs, ys, p_em)["SK"]}
                for r, t in th.items():
                    rows.append((score, direction, rep, r, T.qA(t) - T.qA(refK), p_em, T.pi))
    D = pd.DataFrame(rows, columns=["score", "direction", "rep", "rule", "err", "p_em", "p_true"])
    S = D.groupby(["score", "direction", "rule"]).agg(
        rmse=("err", lambda e: float(np.sqrt((e ** 2).mean()))), bias=("err", "mean"),
        p_em_mean=("p_em", "mean"), p_true=("p_true", "first")).reset_index()
    S.to_csv(out("M2b_natural_subgroups.csv"), index=False)
    log("M2b SCAN-B size split: done")


# ---------------------------------------------------------------- M3 case mix versus scoring variation
def m3(rng, rng_perm, nrep):
    scen = [(1.0, 0.0)] + [(r, l) for r in [0.94, 0.71, 0.59] for l in [0.0, 0.5, 1.0]]
    rows = []
    for c in COH:
        d, m, y = load(c, rng_perm)
        x = d.P2.values.astype(float)[m]; T = Target(x, y, d.P2.values.astype(float))
        A, B = x[y == 0], x[y == 1]; vL = x.var(ddof=1)
        for (Rel, lam) in scen:
            s2 = vL * (1 - Rel) / Rel
            for pi in SHARES:
                for rep in range(nrep):
                    xs, ys = draw(rng, A, B, 400, pi)
                    bd, ba = rng.normal(0, np.sqrt(lam * s2), 2) if s2 > 0 else (0.0, 0.0)
                    xo = xs + bd + (rng.normal(0, np.sqrt((1 - lam) * s2), len(xs)) if s2 > 0 else 0)
                    th = rule_thresholds(xo, ys, T.pi)
                    if th is None:
                        continue
                    for r in ["K", "YJ"]:
                        rows.append((c, Rel, lam, pi, rep, r, T.qA(th[r] - ba)))
        log(f"M3 {c}: done")
    D = pd.DataFrame(rows, columns=["cohort", "reliability", "lab_fraction", "pi", "rep", "rule", "qA"])
    D.to_csv(out("M3_derivations.csv.gz"), index=False)
    res = []
    for (c, r), g0 in D.groupby(["cohort", "rule"]):
        base = g0[g0.reliability == 1.0]
        w0 = base.groupby("pi").qA.var(ddof=1).mean(); b0 = base.groupby("pi").qA.mean().var(ddof=0)
        for (Rel, lam), g in g0[g0.reliability < 1].groupby(["reliability", "lab_fraction"]):
            w = g.groupby("pi").qA.var(ddof=1).mean()
            meas = max(w - w0, 0.0)
            res.append(dict(cohort=c, rule=r, reliability=Rel, lab_fraction=lam,
                            sd_casemix=np.sqrt(b0), sd_sampling=np.sqrt(w0), sd_measurement=np.sqrt(meas),
                            ratio_casemix_to_measurement=np.sqrt(b0 / meas) if meas > 0 else np.inf))
    S = pd.DataFrame(res); S.to_csv(out("M3_summary.csv"), index=False)
    p = S[(S.rule == "K") & (S.reliability == 0.71) & (S.lab_fraction == 0.5)].set_index("cohort").ratio_casemix_to_measurement
    verdict = "case mix larger" if (p > 1).all() else ("measurement larger" if (p < 1).all() else "mixed")
    log(f"M3 primary scenario (K, reliability 0.71, lab fraction 0.5): ratios {p.round(2).to_dict()} -> {verdict}")
    return dict(m3_primary_verdict=verdict)


# ---------------------------------------------------------------- M4 net benefit
def km_surv(time_, event, h):
    if len(time_) == 0:
        return np.nan
    o = np.argsort(time_); t_, e_ = time_[o], event[o]; s = 1.0; n = len(t_)
    for i in range(n):
        if t_[i] > h:
            break
        if e_[i]:
            s *= 1 - 1 / (n - i)
    return s


def net_benefit(pos, time_, event, h, pts):
    """Censored-data net benefit of treating test-positives (Vickers et al. 2008)."""
    ppos = pos.mean(); S = km_surv(time_[pos], event[pos], h) if ppos > 0 else 1.0
    return np.array([ppos * (1 - S) - ppos * S * pt / (1 - pt) for pt in pts])


def m4(rng, rng_perm, nboot):
    O4 = None if (DRY or SELF) else pd.read_csv(os.path.join(R, "A11_O4_relabelling.csv"))
    pts = np.round(np.arange(0.05, 0.301, 0.01), 2); win = (pts >= 0.10) & (pts <= 0.25)
    hz = {"TCGA-BRCA": 60, "METABRIC": 120, "SCAN-B": 60}
    curves, summ = [], []
    for c in COH:
        d, m, y = load(c, rng_perm)
        for score in ["P2", "P1"]:
            v = d[score].values.astype(float); tm = d.TIME.values.astype(float); ev = d.EVENT.values.astype(int)
            ok = np.isfinite(v) & np.isfinite(tm); v, tm, ev = v[ok], tm[ok], ev[ok]
            if DRY:                                                     # outcomes permuted too: no real result seen
                j = rng_perm.permutation(len(tm)); tm, ev = tm[j], ev[j]
            if O4 is not None:
                row = O4[(O4.cohort == c) & (O4.score == score)].iloc[0]; t25, t65 = row.t_pi25, row.t_pi65
            else:
                x = d[score].values.astype(float)[m]; t25, t65 = np.quantile(x, .75), np.quantile(x, .6)
            x = d[score].values.astype(float)[m]; tYJ = rule_thresholds(x, y, y.mean())["YJ"]
            strat = {"K_derived_25": v > t25, "K_derived_65": v > t65, "YJ_full_cohort": v > tYJ,
                     "treat_all": np.ones(len(v), bool)}
            for sname, pos in strat.items():
                nb = net_benefit(pos, tm, ev, hz[c], pts)
                for pt, val in zip(pts, nb):
                    curves.append((c, score, sname, pt, val))
            diff = net_benefit(strat["K_derived_25"], tm, ev, hz[c], pts) - net_benefit(strat["K_derived_65"], tm, ev, hz[c], pts)
            bs = []
            for _ in range(nboot):
                i = rng.integers(0, len(v), len(v))
                bs.append(np.mean((net_benefit(strat["K_derived_25"][i], tm[i], ev[i], hz[c], pts)
                                   - net_benefit(strat["K_derived_65"][i], tm[i], ev[i], hz[c], pts))[win]))
            lo, hi = np.percentile(bs, [2.5, 97.5])
            summ.append(dict(cohort=c, score=score, horizon_months=hz[c], n=len(v), events_by_horizon=int(((tm <= hz[c]) & (ev == 1)).sum()),
                             pct_pos_25=100 * strat["K_derived_25"].mean(), pct_pos_65=100 * strat["K_derived_65"].mean(),
                             mean_dNB_10_25=float(diff[win].mean()), ci_lo=lo, ci_hi=hi,
                             dNB_per_1000_10_25=1000 * float(diff[win].mean()),
                             ci_excludes_0=bool(lo > 0 or hi < 0)))
            log(f"M4 {c} {score}: done")
    pd.DataFrame(curves, columns=["cohort", "score", "strategy", "pt", "net_benefit"]).to_csv(out("M4_curves.csv"), index=False)
    S = pd.DataFrame(summ); S.to_csv(out("M4_summary.csv"), index=False)
    p = S[(S.score == "P2") & S.cohort.isin(["METABRIC", "SCAN-B"])]
    return dict(m4_ci_excludes_0=p.set_index("cohort").ci_excludes_0.to_dict())


# ---------------------------------------------------------------- M5 two-threshold (grey-zone) design
def parse81538(path):
    import gzip
    rows = []; gsm = ttl = None
    with gzip.open(path, "rt") as f:
        for line in f:
            if line.startswith("!Sample_geo_accession"): gsm = [v.strip('"') for v in line.rstrip("\n").split("\t")[1:]]
            if line.startswith("!Sample_title"): ttl = [v.strip('"') for v in line.rstrip("\n").split("\t")[1:]]
            if line.startswith("!Sample_characteristics_ch1"):
                rows.append([v.strip('"') for v in line.rstrip("\n").split("\t")[1:]])
    meta = pd.DataFrame({"title": ttl, "gsm": gsm})
    for vals in rows:
        k = vals[0].split(": ", 1)[0] if ": " in vals[0] else vals[0]
        meta[k.strip()] = [v.split(": ", 1)[1] if ": " in v else np.nan for v in vals]
    num = lambda c: pd.to_numeric(meta[c], errors="coerce")
    meta["ER"] = num("er consensus"); meta["HER2"] = num("her2 consensus"); meta["K"] = num("ki67 consensus")
    meta["PAM50"] = meta["pam50 subtype"]
    el = meta[meta.ER.isin([1, 2, 3]) & (meta.HER2 == 0)]
    lum = el[el.PAM50.isin(["LumA", "LumB"])].dropna(subset=["K"])
    return el, lum


def m5(rng_perm, path):
    el, lum = parse81538(path)
    log(f"GSE81538 identity check: eligible {len(el)}, LumA {(lum.PAM50=='LumA').sum()}, LumB {(lum.PAM50=='LumB').sum()} (expected 256, 147, 85)")
    assert (len(el), (lum.PAM50 == "LumA").sum(), (lum.PAM50 == "LumB").sum()) == (256, 147, 85), "GSE81538 identity check failed"
    k = lum.K.values.astype(float); yk = (lum.PAM50.values == "LumB").astype(int)
    if DRY:
        yk = rng_perm.permutation(yk)
    Ak = np.sort(k[yk == 0])
    q5 = 100 * np.searchsorted(Ak, 5, side="right") / len(Ak)          # Ki-67 <= 5%: low
    q30 = 100 * np.searchsorted(Ak, 30, side="left") / len(Ak)          # Ki-67 >= 30%: high
    ki = []
    for pt in PIS:
        o = weighted_optima(k[yk == 0], k[yk == 1], pt / 100)
        ki.append(dict(pi=pt, K_opt_ki67=o["K"], ACC_opt_ki67=o["ACC"],
                       K_inside_band=bool(5 < o["K"] < 30), ACC_inside_band=bool(5 < o["ACC"] < 30)))
    pd.DataFrame(ki).to_csv(out("M5_ki67_optima.csv"), index=False)
    D = None if (DRY or SELF) else pd.read_csv(os.path.join(R, "A11_derivations.csv.gz"))
    O4 = None if (DRY or SELF) else pd.read_csv(os.path.join(R, "A11_O4_relabelling.csv"))
    rows = []
    for c in COH:
        d, m, y = load(c, rng_perm)
        for score in ["P2", "P1"]:
            x = d[score].values.astype(float)[m]; T = Target(x, y, d[score].values.astype(float))
            lo_t, hi_t = np.percentile(T.A, q5), np.percentile(T.A, q30)   # band in score units
            band = (x > lo_t) & (x < hi_t)
            if O4 is not None:
                r = O4[(O4.cohort == c) & (O4.score == score)].iloc[0]; a_, b_ = sorted([r.t_pi25, r.t_pi65])
                g = D[(D.cohort == c) & (D.score == score) & (D.rule == "K") & (D.n == 400) & D.pi.isin(SHARES)]
                r95 = np.percentile(g.qA, [2.5, 97.5])
            else:
                a_, b_ = np.quantile(x, [.6, .75]); r95 = (np.nan, np.nan)
            relab = (x > a_) & (x <= b_)
            rows.append(dict(cohort=c, score=score, qA_low=q5, qA_high=q30,
                             pct_luminal_indeterminate=100 * band.mean(),
                             pct_relabelled_single=100 * relab.mean(),
                             pct_of_relabelled_inside_band=100 * band[relab].mean() if relab.any() else np.nan,
                             K_qA_2p5=r95[0], K_qA_97p5=r95[1],
                             K_range_inside_band=bool(r95[0] > q5 and r95[1] < q30) if np.isfinite(r95[0]) else None))
    S = pd.DataFrame(rows); S.to_csv(out("M5_grey_zone.csv"), index=False)
    p = S[S.score == "P2"]
    contained = bool((p.pct_of_relabelled_inside_band >= 90).all())
    log(f"M5: band q_A ({q5:.1f}, {q30:.1f}); >= 90% of relabelled tumors inside band in all cohorts (P2): {contained}")
    return dict(m5_contained=contained, m5_band_qA=[q5, q30])


# ---------------------------------------------------------------- M6 planning tables and intervals (Amendment 11 derivations)
def m6(rng, nboot):
    if DRY or SELF:
        log("M6 skipped in test modes (uses registered Amendment 11 derivations)"); return {}
    D = pd.read_csv(os.path.join(R, "A11_derivations.csv.gz"))
    P = (D.groupby(["cohort", "score", "rule", "n", "pi"]).qA
         .agg(median="median", p2_5=lambda v: np.percentile(v, 2.5), p97_5=lambda v: np.percentile(v, 97.5), sd="std")
         .reset_index())
    P["halfwidth95"] = (P.p97_5 - P.p2_5) / 2
    for tgt in [5, 10]:                                                   # sqrt(n) extrapolation from n = 1000
        P[f"n_for_halfwidth_{tgt}"] = np.where(P.n == 1000, np.ceil(1000 * (P.halfwidth95 / tgt) ** 2), np.nan)
    P.to_csv(out("M6_planning.csv"), index=False)
    ci = []
    for (c, s, r), g in D[(D.n == 400) & D.pi.isin(SHARES)].groupby(["cohort", "score", "rule"]):
        by = [g[g.pi == p].qA.values for p in SHARES]
        def frac(arrs):
            mm = np.array([a.mean() for a in arrs]); w = np.mean([a.var(ddof=1) for a in arrs]); b = mm.var(ddof=0)
            return b / (b + w)
        est = frac(by); bs = [frac([a[rng.integers(0, len(a), len(a))] for a in by]) for _ in range(nboot)]
        ci.append(dict(cohort=c, score=s, rule=r, frac_casemix=est, ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5)))
    pd.DataFrame(ci).to_csv(out("M6_casemix_share_ci.csv"), index=False)
    med = D[D.n == 1000].groupby(["cohort", "score", "rule", "pi"]).qA.median().reset_index()
    sl = []
    for (c, s, r), g in med.groupby(["cohort", "score", "rule"]):
        for name, rng_ in {"15_45": [15, 25, 35, 45], "45_65": [45, 55, 65], "15_65": PIS}.items():
            h = g[g.pi.isin(rng_)]; sl.append(dict(cohort=c, score=s, rule=r, range=name, slope=np.polyfit(h.pi, h.qA, 1)[0]))
    pd.DataFrame(sl).to_csv(out("M6_slopes_by_range.csv"), index=False)
    log("M6: planning table, case-mix share intervals and slopes by range written")
    return {}


def main():
    if len(ARGS) < 1:
        sys.exit("give the path to GSE81538_series_matrix.txt.gz")
    rng = np.random.default_rng(SEED); rng_perm = np.random.default_rng(1)
    log(f"Amendment 13 run, mode={'DRY RUN (permuted labels)' if DRY else ('SELF-TEST (synthetic)' if SELF else 'REGISTERED')}, seed={SEED}")
    log(f"s27 SHA-256 {hashlib.sha256(open(S27,'rb').read()).hexdigest()}")
    log(f"s34 SHA-256 {hashlib.sha256(open(os.path.abspath(__file__),'rb').read()).hexdigest()}")
    log(f"GSE81538 file SHA-256 {hashlib.sha256(open(ARGS[0],'rb').read()).hexdigest()}")
    log(f"python {sys.version.split()[0]}, numpy {np.__version__}, pandas {pd.__version__}")
    fast = DRY or SELF
    dec = {"mode": "dryrun" if DRY else ("selftest" if SELF else "registered"), "seed": SEED}
    dec.update(m1(rng_perm))
    dec.update(m2(rng, rng_perm, 20 if fast else 200)); m2b(rng, rng_perm, 50 if fast else 500)
    dec.update(m3(rng, rng_perm, 30 if fast else 300))
    dec.update(m4(rng, rng_perm, 50 if fast else 1000))
    dec.update(m5(rng_perm, ARGS[0]))
    dec.update(m6(rng, 1000))
    json.dump(dec, open(out("decision.json"), "w"), indent=1, default=str)
    log("done")


if __name__ == "__main__":
    main()
