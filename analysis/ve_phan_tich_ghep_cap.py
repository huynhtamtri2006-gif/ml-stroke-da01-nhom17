"""DA01-022 figures from aggregated results, no model fitting."""

import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt


def plot(summary,tests,folder):
    table=summary.set_index("config_id")
    pca=summary[summary.config_id.str.match(r"pca_k\d\d$")].copy()
    pca["k"]=pca.config_id.str[-2:].astype(int)
    metrics=("pr_auc_trapezoid","average_precision","f1")
    fig,axes=plt.subplots(1,3,figsize=(15,4),layout="constrained")
    for ax,metric in zip(axes,metrics):
        ax.errorbar(pca.k,pca[metric+"_mean"],yerr=pca[metric+"_std"],fmt="o-",capsize=2,label="PCA + weighted LR")
        ref=table.loc["weighted_lr_full"]
        ax.axhline(ref[metric+"_mean"],color="black",linestyle="--",label="Full weighted LR mean")
        ax.set(xlabel="PCA dimensions k",ylabel=metric+" (0-1)",title=metric)
        ax.set_xticks([2,5,9,13,17,21]);ax.legend(fontsize=8)
        ax.grid(alpha=.2)
    fig.suptitle("25 paired CV folds: mean +/- sample std (ddof=1), not confidence intervals")
    fig.savefig(folder/"k_curves.png",dpi=150);plt.close(fig)
    names=["always_negative","logistic_numpy_unweighted","logistic_sklearn_balanced","random_forest_balanced","weighted_lr_full","pca_k02","pca_k09","pca_k21","lda_1d"]
    selected=table.loc[names]
    fig,axes=plt.subplots(1,3,figsize=(16,6),layout="constrained")
    positions=np.arange(len(names))
    for ax,metric in zip(axes,metrics):
        ax.errorbar(selected[metric+"_mean"],positions,xerr=selected[metric+"_std"],fmt="o",capsize=3)
        ax.set_yticks(positions,names,fontsize=8);ax.invert_yaxis()
        ax.set(xlabel=metric+" mean +/- sample std",title=metric)
        ax.grid(axis="x",alpha=.2)
    fig.suptitle("Fixed display subset; all 29 configurations in CSV. Constant-score trapezoidal PR-AUC needs endpoint caveat.")
    fig.savefig(folder/"baselines.png",dpi=150);plt.close(fig)
    primary=tests[tests.metric=="pr_auc_trapezoid"]
    fig,ax=plt.subplots(figsize=(11,11),layout="constrained")
    positions=np.arange(len(primary))
    ax.errorbar(primary.mean_difference,positions,xerr=primary.std_difference_ddof1,fmt="o",capsize=3)
    ax.axvline(0,color="black",linestyle="--")
    ax.set_yticks(positions,primary.candidate,fontsize=8);ax.invert_yaxis()
    ax.set(xlabel="Candidate - full weighted LR PR-AUC; mean +/- sample std of 25 differences",
           title="Paired descriptive deltas; not confidence intervals or independent CV significance")
    ax.grid(axis="x",alpha=.2)
    fig.savefig(folder/"paired_deltas.png",dpi=150);plt.close(fig)
