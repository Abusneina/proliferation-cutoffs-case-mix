"""s35_figures_v4.py  Figures for manuscript v4.0 (Amendment 13). 174 mm wide, 600 dpi RGB TIFF (LZW), no titles inside.
Figs 1-4: the revision TIFFs of 13 Nov 2026 with the amber series recolored to magenta (hue 20-55 deg -> 320 deg;
saturation and value kept). Figs 5-6: drawn from results/A13_*.csv.
Usage: python3 -I code/s35_figures_v4.py <output folder>"""
import os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.colors as mc
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, ".."))
RS = os.path.join(ROOT, "results"); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})

def recolor(src, dst):
    a = np.asarray(Image.open(src).convert("RGB")).astype(float) / 255
    h = mc.rgb_to_hsv(a); hue = h[..., 0] * 360
    m = (hue >= 20) & (hue <= 55) & (h[..., 1] > 0.05)
    h[..., 0] = np.where(m, 320 / 360, h[..., 0])
    Image.fromarray((mc.hsv_to_rgb(h) * 255).round().astype(np.uint8)).save(dst, compression="tiff_lzw", dpi=(600, 600))
    print(f"{os.path.basename(dst)}: {int(m.sum())} pixels recolored", flush=True)
for i in [1, 2, 3, 4]:
    recolor(os.path.join(ROOT, "figures", f"2026-11-13_Fig{i}_revision.tiff"), os.path.join(OUT, f"Fig{i}.tiff"))

COL = {"TCGA-BRCA": "#7B5EA7", "METABRIC": "#c20e86", "SCAN-B": "#A63D40"}
MK = {"TCGA-BRCA": "o", "METABRIC": "s", "SCAN-B": "^"}; LS = {"TCGA-BRCA": "-", "METABRIC": "--", "SCAN-B": "-."}
C3 = ["TCGA-BRCA", "METABRIC", "SCAN-B"]; GREYS = ["#2B2B2B", "#8C8C8C", "#D2D2D2"]
def letter(ax, s): ax.text(-0.18, 1.02, s, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")
def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=600, bbox_inches="tight")
    Image.open(os.path.join(OUT, name + ".png")).convert("RGB").save(os.path.join(OUT, name + ".tiff"), compression="tiff_lzw", dpi=(600, 600))
    plt.close(fig); print(f"{name}.tiff written", flush=True)
def bars(ax, groups, series, vals, labels):
    x = np.arange(len(groups)); w = 0.8 / len(series)
    for j, s in enumerate(series):
        ax.bar(x + (j - (len(series) - 1) / 2) * w, [vals[(g, s)] for g in groups], w, color=GREYS[j], edgecolor="#2B2B2B", lw=0.5, label=labels[j])
    ax.set_xticks(x); ax.set_xticklabels(groups)

# Figure 5: correction without a reference test (M2, M2b)
S = pd.read_csv(f"{RS}/A13_M2_summary.csv"); S = S[(S.score == "P2") & (S.n_tgt == 400) & S.shifted]
v = {(c, r): S[(S.cohort == c) & (S.rule == r)].rmse.iloc[0] for c in C3 for r in S.rule.unique()}
D = pd.read_csv(f"{RS}/A13_M2_derivations.csv.gz"); D = D[(D.score == "P2") & (D.n_tgt == 400)]; D["shift"] = (D.p_tgt - D.p_src).abs()
B = pd.read_csv(f"{RS}/A13_M2b_natural_subgroups.csv"); B = B[B.score == "P2"]
vb = {(d, r): B[(B.direction == d) & (B.rule == r)].rmse.iloc[0] for d in B.direction.unique() for r in B.rule.unique()}
fig, ax = plt.subplots(2, 2, figsize=(6.85, 5.0))
bars(ax[0, 0], C3, ["K", "SK_EM", "SK_oracle"], v, ["Kappa, uncorrected", "Kappa, share estimated", "Kappa, true share"])
ax[0, 0].set_ylabel("Error (quantile points)"); ax[0, 0].set_ylim(0, 20); ax[0, 0].legend(loc="upper right")
bars(ax[0, 1], C3, ["ACC", "ACCoff_EM", "ACCoff_oracle"], v, ["Accuracy, uncorrected", "Accuracy offset, share estimated", "Accuracy offset, true share"])
ax[0, 1].set_ylim(0, 20); ax[0, 1].legend(loc="upper right")
for c in C3:
    for r, ls in [("K", "-"), ("SK_EM", ":")]:
        g = D[(D.cohort == c) & (D.rule == r)].groupby("shift").err.apply(lambda e: np.sqrt((e ** 2).mean()))
        ax[1, 0].plot(g.index, g.values, ls=ls, marker=MK[c], color=COL[c], ms=4, lw=1.3)
for c in C3: ax[1, 0].plot([], [], marker=MK[c], color=COL[c], ls="none", label=c)
ax[1, 0].plot([], [], "k-", label="Uncorrected"); ax[1, 0].plot([], [], "k:", label="Share estimated")
ax[1, 0].set_xlabel("Difference in luminal B share (points)"); ax[1, 0].set_ylabel("Error (quantile points)")
ax[1, 0].set_xticks([0, 10, 20, 30, 40]); ax[1, 0].set_yticks([0, 5, 10, 15, 20, 25]); ax[1, 0].set_ylim(0, 26); ax[1, 0].legend(loc="upper left", ncol=2)
bars(ax[1, 1], ["small_to_large", "large_to_small"], ["K", "SK_EM", "SK_oracle"], vb, ["Uncorrected", "Share estimated", "True share"])
ax[1, 1].set_xticklabels(["Small to large tumors", "Large to small tumors"]); ax[1, 1].set_ylim(0, 20); ax[1, 1].legend(loc="upper right")
for a in ax.flat: a.margins(x=0.04)
for a, l in zip(ax.flat, "abcd"): letter(a, l)
fig.tight_layout(); save(fig, "Fig5")

# Figure 6: scoring variation (M3) and net benefit (M4)
M3 = pd.read_csv(f"{RS}/A13_M3_summary.csv"); M3 = M3[M3.rule == "K"]
M4 = pd.read_csv(f"{RS}/A13_M4_curves.csv"); M4 = M4[M4.score == "P2"]
fig, ax = plt.subplots(1, 2, figsize=(6.85, 2.9))
sc = [(r, l) for r in [0.94, 0.71, 0.59] for l in [0.0, 0.5, 1.0]]
for k, c in enumerate(C3):
    g = M3[M3.cohort == c].set_index(["reliability", "lab_fraction"])
    ax[0].plot(np.arange(len(sc)) + (k - 1) * 0.18, [g.loc[s, "sd_measurement"] for s in sc], marker=MK[c], color=COL[c], ls="none", ms=4.5, label=c)
    ax[0].axhline(g.sd_casemix.iloc[0], color=COL[c], ls=LS[c], lw=1)
ax[0].plot([], [], color="#6B6B6B", lw=1, label="Case mix (lines)")
ax[0].set_xticks(range(len(sc))); ax[0].set_xticklabels([f"{r:.2f}\n{l:g}" for r, l in sc])
ax[0].set_xlabel("Reliability / laboratory fraction"); ax[0].set_ylabel("SD of derived cut-off\n(luminal A quantile points)")
ax[0].set_ylim(-1, 36); ax[0].legend(loc="upper left")
for c in C3:
    g = M4[M4.cohort == c].pivot_table(index="pt", columns="strategy", values="net_benefit")
    ax[1].plot(100 * g.index, 1000 * (g.K_derived_25 - g.K_derived_65), color=COL[c], ls=LS[c], lw=1.5, label=c)
ax[1].axvspan(10, 25, color="#EEEEEE", lw=0, zorder=0); ax[1].axhline(0, color="#6B6B6B", lw=0.8)
ax[1].set_xlabel("Threshold probability (%)"); ax[1].set_ylabel("Net benefit, 25% minus 65%\n(per 1,000 patients)")
ax[1].set_ylim(-60, 75); ax[1].legend(loc="upper left"); ax[1].margins(x=0.02)
for a, l in zip(ax, "ab"): letter(a, l)
fig.tight_layout(); save(fig, "Fig6")
