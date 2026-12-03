"""s38_amendment14.py  Amendment 14: a label-shift diagnostic for the correction from unlabeled scores (D1), and the
position of the relabeling zone relative to two-threshold bands of equal width (D2).

Usage:
  python3 -I s38_amendment14.py --selftest   # synthetic data with known label shift and known spectrum shift
  python3 -I s38_amendment14.py --dryrun     # real cohorts with PAM50 labels permuted
  python3 -I s38_amendment14.py              # registered run
Inputs : results/cohort_*.csv; results/A11_O4_relabelling.csv; functions of s34_amendment13.py (imported unchanged,
         SHA-256 checked; its registered log is protected). Outputs: results/A14_*.csv, A14_decision.json, A14_run.log.
"""
import os, sys, json, time, hashlib, importlib.util
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(HERE, "..", "results"))
DRY = "--dryrun" in sys.argv; SELF = "--selftest" in sys.argv
SUF = "_DRYRUN" if DRY else ("_SELFTEST" if SELF else "")
SEED = 2026120314
SHARES = [25, 35, 45, 55, 65]
NREP_W, NREP_N, NBOOT = (8, 20, 50) if (DRY or SELF) else (20, 100, 100)
ALPHA = 0.05

# ---- import Amendment 13 functions unchanged; protect its registered log
S34 = os.path.join(HERE, "s34_amendment13.py")
assert hashlib.sha256(open(S34, "rb").read()).hexdigest() == "56bfa28c9a153b31bfd37bbbd5db76493bc298589349478c87a9f871943890d8", "s34 changed"
logs = {f: open(os.path.join(R, f), "rb").read() for f in ["A13_run.log", "A11_run.log"]}
_argv = sys.argv; sys.argv = [S34] + (["--selftest"] if SELF else [])   # s34 reads its mode from argv at import
spec = importlib.util.spec_from_file_location("s34", S34); s34 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s34)
sys.argv = _argv; s34.LOG.close()
for f, b in logs.items(): open(os.path.join(R, f), "wb").write(b)
for stray in ["A13_run_SELFTEST.log"]:
    p = os.path.join(R, stray)
    if SELF and os.path.exists(p) and os.path.getsize(p) == 0: os.remove(p)
rule_thresholds, Target, logistic, em_prior, draw = s34.rule_thresholds, s34.Target, s34.logistic, s34.em_prior, s34.draw
COH = s34.COH

T0 = time.time()
LOG = open(os.path.join(R, f"A14_run{SUF}.log"), "w")
def log(m):
    s = f"[{time.time()-T0:7.1f}s] {m}"; print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
def out(name):
    stem, ext = name.split(".", 1); return os.path.join(R, f"A14_{stem}{SUF}.{ext}")


def synthetic(cname, rng):
    """Self-test cohort: luminal A N(0,1), luminal B N(1.6,1); a 'size' split whose large group is shifted by +0.5 SD
    within each subtype (spectrum change), so the diagnostic should flag it and pass within-cohort pairs."""
    n = {"TCGA-BRCA": 573, "METABRIC": 1397, "SCAN-B": 2425}[cname]
    y = (rng.random(n) < .3).astype(int); big = rng.random(n) < .35
    x = rng.normal(0, 1, n) + 1.6 * y + 0.5 * big
    return pd.DataFrame(dict(P2=x, PAM50=np.where(y == 1, "LumB", "LumA"), SIZE=np.where(big, 30, 10),
                             NODE=np.where(rng.random(n) < .4, "1to3", "NodeNegative"), AGE_N=rng.integers(30, 85, n)))


def load(cname, rng_perm):
    d = synthetic(cname, np.random.default_rng(7)) if SELF else pd.read_csv(os.path.join(R, COH[cname]), low_memory=False)
    m = d.PAM50.isin(["LumA", "LumB"]).values
    lab = d.PAM50.values[m].copy()
    if DRY:
        lab = rng_perm.permutation(lab)
    return d, m, (lab == "LumB").astype(int)


def ks_mixture(xt, A, B, p):
    """Kolmogorov-Smirnov distance between the target ECDF and the source mixture (1-p) F_A + p F_B."""
    g = np.sort(np.r_[xt, A, B]); xt = np.sort(xt)
    Ft = np.searchsorted(xt, g, side="right") / len(xt)
    Fm = (1 - p) * np.searchsorted(A, g, side="right") / len(A) + p * np.searchsorted(B, g, side="right") / len(B)
    return float(np.abs(Ft - Fm).max())


def diagnostic(rng, xs, ys, xt):
    """Fit source model, estimate the target share by EM, and test the target against the source mixture at that share
    with a bootstrap that repeats the whole procedure: each replicate resamples the source set (so the source's own
    sampling error is included), draws a target of the same size from the original source mixture at the estimated
    share, refits the logistic model and re-estimates the share. Returns (p_em, ks, p_value, slope)."""
    b0, b1 = logistic(xs, ys); p_s = ys.mean()
    A, B = np.sort(xs[ys == 0]), np.sort(xs[ys == 1])
    post = lambda x, c0, c1: 1 / (1 + np.exp(-(c0 + c1 * x)))
    p_em = em_prior(post(xt, b0, b1), p_s); ks = ks_mixture(xt, A, B, p_em)
    n = len(xt); exceed = 0
    for _ in range(NBOOT):
        As, Bs = np.sort(rng.choice(A, len(A), replace=True)), np.sort(rng.choice(B, len(B), replace=True))
        c0, c1 = logistic(np.r_[As, Bs], np.r_[np.zeros(len(As)), np.ones(len(Bs))])
        nb = rng.binomial(n, p_em)
        xb = np.r_[rng.choice(A, n - nb, replace=True), rng.choice(B, nb, replace=True)]
        pb = em_prior(post(xb, c0, c1), p_s)
        exceed += ks_mixture(xb, As, Bs, pb) >= ks
    return p_em, ks, (1 + exceed) / (NBOOT + 1), b1


# ---------------------------------------------------------------- D1a within cohorts (label shift holds by design)
def d1_within(rng, rng_perm):
    rows = []
    for c in COH:
        d, m, y = load(c, rng_perm)
        x = d.P2.values.astype(float)[m]; A, B = x[y == 0], x[y == 1]
        for ps in SHARES:
            for pt in SHARES:
                for rep in range(NREP_W):
                    xs, ys = draw(rng, A, B, 400, ps); xt, _ = draw(rng, A, B, 400, pt)
                    p_em, ks, pv, b1 = diagnostic(rng, xs, ys, xt)
                    if b1 > 0:
                        rows.append((c, ps, pt, rep, p_em, ks, pv))
        log(f"D1a {c}: done")
    D = pd.DataFrame(rows, columns=["cohort", "p_src", "p_tgt", "rep", "p_em", "ks", "p_value"])
    D.to_csv(out("D1_within.csv.gz"), index=False)
    S = D.assign(flag=D.p_value < ALPHA).groupby("cohort").agg(n=("flag", "size"), flag_rate=("flag", "mean")).reset_index()
    S.to_csv(out("D1_within_summary.csv"), index=False)
    return S


# ---------------------------------------------------------------- D1b between natural subgroups of SCAN-B
def d1_natural(rng, rng_perm):
    d, m, y = load("SCAN-B", rng_perm)
    L = d[m].copy(); L["y"] = y
    node = L.NODE.map({"NodeNegative": 0, "1to3": 1, "4toX": 1})
    splits = {"size_le20_vs_gt20": (L.SIZE <= 20, L.SIZE > 20), "node_neg_vs_pos": (node == 0, node == 1),
              "age_lt50_vs_ge50": (L.AGE_N < 50, L.AGE_N >= 50)}
    rows = []
    for sname, (g1, g2) in splits.items():
        for direction, (gd, gt) in {"1to2": (g1, g2), "2to1": (g2, g1)}.items():
            gd, gt = gd.fillna(False).values, gt.fillna(False).values
            xd, yd = L.P2.values[gd].astype(float), L.y.values[gd]
            xt, yt = L.P2.values[gt].astype(float), L.y.values[gt]
            T = Target(xt, yt, xt); refK = rule_thresholds(xt, yt, T.pi)["K"]
            for rep in range(-1, NREP_N):                        # rep -1: the whole derivation subgroup as source
                if rep < 0:
                    xs, ys = xd, yd
                else:
                    i = rng.integers(0, len(xd), min(400, len(xd))); xs, ys = xd[i], yd[i]
                p_em, ks, pv, b1 = diagnostic(rng, xs, ys, xt)
                if b1 <= 0:
                    continue
                th = rule_thresholds(xs, ys, p_em)
                err = T.qA(th["SK"]) - T.qA(refK) if th is not None else np.nan
                rows.append((sname, direction, rep, len(xt), p_em, T.pi, ks, pv, err))
            log(f"D1b {sname} {direction}: done")
    D = pd.DataFrame(rows, columns=["split", "direction", "rep", "n_target", "p_em", "p_true", "ks", "p_value", "err_sk_em"])
    D.to_csv(out("D1_natural.csv.gz"), index=False)
    W = D[D.rep < 0][["split", "direction", "p_em", "p_value", "err_sk_em"]].rename(
        columns={"p_em": "whole_p_em", "p_value": "whole_p_value", "err_sk_em": "whole_err_sk_em"})
    D = D[D.rep >= 0]
    S = (D.assign(flag=D.p_value < ALPHA).groupby(["split", "direction"])
         .agg(n=("flag", "size"), flag_rate=("flag", "mean"), n_target=("n_target", "first"),
              rmse_sk_em=("err_sk_em", lambda e: float(np.sqrt(np.nanmean(e ** 2))))).reset_index())
    fl = D.assign(flag=D.p_value < ALPHA).groupby(["split", "direction", "flag"]).err_sk_em.apply(
        lambda e: float(np.sqrt(np.nanmean(e ** 2)))).unstack()
    S = S.merge(fl.rename(columns={False: "rmse_if_passed", True: "rmse_if_flagged"}).reset_index(), on=["split", "direction"], how="left")
    S = S.merge(W, on=["split", "direction"], how="left")
    S.to_csv(out("D1_natural_summary.csv"), index=False)
    return S


# ---------------------------------------------------------------- D2 relabeling zone against equal-width bands
def d2(rng_perm):
    O4 = None if (DRY or SELF) else pd.read_csv(os.path.join(R, "A11_O4_relabelling.csv"))
    lo_ikwg, hi_ikwg = 26.53061224489796, 93.87755102040816     # Amendment 13 M5 (GSE81538 luminal A quantiles of 5% and 30%)
    w = hi_ikwg - lo_ikwg
    rows = []
    for c in COH:
        d, m, y = load(c, rng_perm); x = d.P2.values.astype(float)[m]; T = Target(x, y, d.P2.values.astype(float))
        if O4 is not None:
            r = O4[(O4.cohort == c) & (O4.score == "P2")].iloc[0]; a, b = sorted([r.t_pi25, r.t_pi65])
        else:
            a, b = np.quantile(x, [.6, .75])
        qx = np.array([T.qA(v) for v in x]); relab = (x > a) & (x <= b)
        for lo in list(np.arange(0, 100 - w + 1e-9, 2.5)) + [lo_ikwg]:
            band = (qx > lo) & (qx < lo + w)
            rows.append(dict(cohort=c, band_low=round(lo, 2), band_high=round(lo + w, 2), ikwg=bool(abs(lo - lo_ikwg) < 1e-6),
                             pct_relabelled_inside=100 * band[relab].mean(), pct_luminal_indeterminate=100 * band.mean()))
        rows.append(dict(cohort=c, band_low=T.qA(a), band_high=T.qA(b), ikwg=False, zone=True,
                         pct_relabelled_inside=100.0, pct_luminal_indeterminate=100 * relab.mean()))
    D = pd.DataFrame(rows); D.to_csv(out("D2_bands.csv"), index=False)
    log("D2: done"); return D


def main():
    rng = np.random.default_rng(SEED); rng_perm = np.random.default_rng(1)
    log(f"Amendment 14 run, mode={'DRY RUN' if DRY else ('SELF-TEST' if SELF else 'REGISTERED')}, seed={SEED}, "
        f"reps within={NREP_W}, reps natural={NREP_N}, bootstrap={NBOOT}")
    log(f"s34 SHA-256 {hashlib.sha256(open(S34,'rb').read()).hexdigest()}")
    log(f"s38 SHA-256 {hashlib.sha256(open(os.path.abspath(__file__),'rb').read()).hexdigest()}")
    log(f"python {sys.version.split()[0]}, numpy {np.__version__}, pandas {pd.__version__}")
    W = d1_within(rng, rng_perm); N = d1_natural(rng, rng_perm); d2(rng_perm)
    within_ok = bool((W.flag_rate <= 0.10).all())
    sz = N[(N.split == "size_le20_vs_gt20") & (N.direction == "1to2")]
    detects = bool(len(sz) and sz.flag_rate.iloc[0] >= 0.80)
    dec = dict(mode="dryrun" if DRY else ("selftest" if SELF else "registered"), seed=SEED,
               within_flag_rates=W.set_index("cohort").flag_rate.round(4).to_dict(),
               size_small_to_large_flag_rate=float(sz.flag_rate.iloc[0]) if len(sz) else None,
               d1_false_alarm_ok=within_ok, d1_detects_failing_split=detects, d1_usable=within_ok and detects)
    json.dump(dec, open(out("decision.json"), "w"), indent=1)
    log(f"D1 within-cohort flag rates {dec['within_flag_rates']} (rule <= 0.10: {within_ok}); "
        f"size small-to-large flag rate {dec['size_small_to_large_flag_rate']} (rule >= 0.80: {detects})")
    log("done")


if __name__ == "__main__":
    main()
