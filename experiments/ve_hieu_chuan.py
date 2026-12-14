"""Figures from saved DA01-026 scores, without model fitting or k selection."""

import io
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from models.calibration import reliability_table


def plot_results(folder, reports, ks):
    n = len(reports)
    scores = pd.concat([pd.read_csv(io.BytesIO((folder/"folds"/(r["fold"]["fold_id"]+".csv")).read_bytes()),
                                    converters={"score": float}) for r in reports], ignore_index=True)
    scores = scores[scores.role == "evaluation"]
    selected = [ks[i] for i in sorted(set((0, len(ks)//2, len(ks)-1)))]
    fig, axes = plt.subplots(1, len(selected), figsize=(5*len(selected), 4), squeeze=False)
    for ax, k in zip(axes[0], selected):
        for method in ("none", "pava"):
            block = scores[(scores.config_id == f"pca_k{k:02d}") & (scores.calibration == method)]
            bins = [r for r in reliability_table(block.y_true, block.score) if r["n"]]
            ax.plot([r["mean_probability"] for r in bins], [r["fraction_positive"] for r in bins], "o-", label=method)
        ax.plot([0, 1], [0, 1], "--", color="grey")
        ax.set(xlabel="Mean score in bin", ylabel="Fraction positive", title=f"PCA k={k}", xlim=(0, 1), ylim=(0, 1))
        ax.legend()
    fig.suptitle(f"Outer evaluation, {n}/25 folds; pooled repeated rows, descriptive")
    fig.tight_layout()
    fig.savefig(folder/"reliability.png", dpi=150)
    plt.close(fig)
    metrics = pd.DataFrame([row for r in reports for row in r["metrics"]])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for method in ("none", "pava"):
        block = metrics[(metrics.calibration == method) & metrics.config_id.str.startswith("pca_")]
        for ax, metric in zip(axes, ("brier", "pr_auc_trapezoid")):
            grouped = block.groupby("k")[metric]
            ax.errorbar(grouped.mean().index, grouped.mean(), yerr=grouped.std(ddof=1) if n > 1 else None, marker=".", label=method)
            ax.set(xlabel="PCA k", ylabel=metric)
            ax.legend()
    fig.suptitle(f"Outer evaluation, {n}/25 folds; mean +/- sample std, not confidence intervals")
    fig.tight_layout()
    fig.savefig(folder/"brier_pr_auc_by_k.png", dpi=150)
    plt.close(fig)
