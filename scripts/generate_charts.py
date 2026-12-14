"""Generate publication-quality 300-DPI charts for Engagement & Burnout Diagnostics."""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analytics import (
    burnout_risk_breakdown,
    commute_breakdown,
    manager_action_alerts,
    role_burnout_heatmap,
    role_engagement_breakdown,
    stayed_vs_left_comparison,
    tenure_engagement_breakdown,
    travel_breakdown,
)
from src.data_loader import ENGAGEMENT_DIMENSIONS, load_engagement_data

OUT_DIR = ROOT / "reports" / "figures"

PALETTE = {
    "navy": "#0F4C81",
    "teal": "#2A9D8F",
    "amber": "#E9A03B",
    "coral": "#C0392B",
    "slate": "#475569",
}


def setup_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.9,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
            "grid.linewidth": 0.6,
            "font.family": "DejaVu Sans",
            "font.size": 10.0,
            "axes.titlesize": 12.0,
            "axes.titleweight": "bold",
            "axes.labelsize": 10.0,
        }
    )


def save_fig(fig: plt.Figure, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_fig1_engagement_overview(df: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.0))

    stayed = df[df["Attrition"] == 0]["EngagementIndex"]
    left = df[df["Attrition"] == 1]["EngagementIndex"]
    bins = np.linspace(0, 100, 15)
    ax1.hist(stayed, bins=bins, alpha=0.72, color=PALETTE["navy"], label=f"Stayed (mean={stayed.mean():.1f})", density=True)
    ax1.hist(left, bins=bins, alpha=0.65, color=PALETTE["coral"], label=f"Left (mean={left.mean():.1f})", density=True)
    ax1.axvline(50.0, color=PALETTE["amber"], linestyle="--", lw=1.8, label="Low-Engagement Cutoff (50)")
    ax1.set_title("Engagement Index Density: Stayed vs. Left")
    ax1.set_xlabel("Standardized Engagement Index (0-100)")
    ax1.set_ylabel("Density")
    ax1.grid(alpha=0.5)
    ax1.legend(frameon=True, fontsize=8.5)

    svl = stayed_vs_left_comparison(df)
    dims = ["JobSatisfaction", "EnvironmentSatisfaction", "JobInvolvement", "RelationshipSatisfaction", "WorkLifeBalance"]
    short = ["Job Sat.", "Env Sat.", "Job Inv.", "Rel Sat.", "Work-Life"]
    stayed_vals = [float(svl.loc[svl["AttritionLabel"] == "Stayed", d].iloc[0]) for d in dims]
    left_vals = [float(svl.loc[svl["AttritionLabel"] == "Left", d].iloc[0]) for d in dims]

    x = np.arange(len(short))
    w = 0.36
    b1 = ax2.bar(x - w / 2, stayed_vals, width=w, color=PALETTE["navy"], label="Stayed (n=1,233)")
    b2 = ax2.bar(x + w / 2, left_vals, width=w, color=PALETTE["coral"], label="Left (n=237)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(short)
    ax2.set_ylim(0, 3.6)
    ax2.set_ylabel("Mean Score (1-4)")
    ax2.set_title("Satisfaction & Work-Life Dimensions: Stayed vs. Left")
    ax2.grid(axis="y", alpha=0.6)
    ax2.legend(frameon=True, fontsize=8.8)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.06, f"{h:.2f}", ha="center", fontsize=8.2)

    fig.tight_layout(pad=2.0)
    save_fig(fig, "fig1_engagement_overview.png")


def make_fig2_burnout_risk_tiers(df: pd.DataFrame) -> None:
    b_df = burnout_risk_breakdown(df)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.0))

    colors = [PALETTE["teal"], PALETTE["amber"], PALETTE["coral"]]
    bars = ax1.bar(b_df["BurnoutRiskLevel"].astype(str), b_df["AttritionRatePct"], color=colors, width=0.52)
    ax1.set_ylim(0, 40)
    ax1.set_ylabel("Attrition Rate (%)")
    ax1.set_title("Burnout Risk Tiers & Attrition Rate (3.65x Contrast)")
    ax1.grid(axis="y", alpha=0.6)
    for bar, (_, r) in zip(bars, b_df.iterrows()):
        h = bar.get_height()
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            h + 0.8,
            f"{h:.2f}%\n(n={int(r['Employees'])})",
            ha="center",
            fontsize=8.8,
        )

    ot_wlb = df.groupby(["WorkLifeBalance", "OverTime"])["Attrition"].mean().unstack() * 100.0
    x = np.arange(len(ot_wlb))
    w = 0.36
    ax2.bar(x - w / 2, ot_wlb["No"], width=w, color=PALETTE["teal"], label="OverTime = No")
    ax2.bar(x + w / 2, ot_wlb["Yes"], width=w, color=PALETTE["coral"], label="OverTime = Yes")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"WLB {i}" for i in ot_wlb.index])
    ax2.set_ylim(0, 55)
    ax2.set_ylabel("Attrition Rate (%)")
    ax2.set_title("OverTime x Work-Life Balance Interaction on Attrition")
    ax2.grid(axis="y", alpha=0.6)
    ax2.legend(frameon=True, fontsize=8.8)

    fig.tight_layout(pad=2.0)
    save_fig(fig, "fig2_burnout_risk_tiers.png")


def make_fig3_workload_stressors(df: pd.DataFrame) -> None:
    tr_df = travel_breakdown(df)
    cm_df = commute_breakdown(df)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.9))

    b1 = ax1.bar(tr_df["BusinessTravel"].astype(str), tr_df["AttritionRatePct"], color=[PALETTE["teal"], PALETTE["amber"], PALETTE["coral"]], width=0.5)
    ax1.set_ylim(0, 30)
    ax1.set_ylabel("Attrition Rate (%)")
    ax1.set_title("Business Travel Frequency vs. Attrition (3.11x Contrast)")
    ax1.grid(axis="y", alpha=0.6)
    for bar, (_, r) in zip(b1, tr_df.iterrows()):
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.7, f"{h:.2f}%\n(n={int(r['Employees'])})", ha="center", fontsize=8.8)

    b2 = ax2.bar(cm_df["CommuteBand"].astype(str), cm_df["AttritionRatePct"], color=[PALETTE["navy"], PALETTE["amber"], PALETTE["coral"]], width=0.5)
    ax2.set_ylim(0, 26)
    ax2.set_ylabel("Attrition Rate (%)")
    ax2.set_title("Commute Distance vs. Attrition")
    ax2.grid(axis="y", alpha=0.6)
    for bar, (_, r) in zip(b2, cm_df.iterrows()):
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.6, f"{h:.2f}%\n(n={int(r['Employees'])})", ha="center", fontsize=8.8)

    fig.tight_layout(pad=2.0)
    save_fig(fig, "fig3_workload_stressors.png")


def make_fig4_role_and_tenure(df: pd.DataFrame) -> None:
    role_df = role_engagement_breakdown(df).sort_values("BurnoutRiskScore", ascending=True)
    ten_df = tenure_engagement_breakdown(df)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))

    bars = ax1.barh(role_df["JobRole"], role_df["BurnoutRiskScore"], color=PALETTE["navy"], alpha=0.88)
    ax1.set_xlim(0, 42)
    ax1.set_xlabel("Mean Burnout Risk Score (0-100)")
    ax1.set_title("Burnout Risk Score by Job Role")
    ax1.grid(axis="x", alpha=0.6)
    for bar, (_, r) in zip(bars, role_df.iterrows()):
        w = bar.get_width()
        ax1.text(w + 0.6, bar.get_y() + bar.get_height() / 2, f"{w:.1f} (Eng {r['EngagementIndex']:.1f})", va="center", fontsize=8.3)

    ax2.plot(ten_df["TenureBand"].astype(str), ten_df["EngagementIndex"], marker="o", lw=2.4, color=PALETTE["navy"], label="Engagement Index")
    ax2_r = ax2.twinx()
    ax2_r.plot(ten_df["TenureBand"].astype(str), ten_df["BurnoutRiskScore"], marker="s", lw=2.2, linestyle="--", color=PALETTE["coral"], label="Burnout Risk Score")
    ax2.set_ylabel("Mean Engagement Index (0-100)", color=PALETTE["navy"])
    ax2_r.set_ylabel("Mean Burnout Risk Score (0-100)", color=PALETTE["coral"])
    ax2.set_title("Engagement & Burnout Across Company Tenure")
    ax2.grid(alpha=0.5)

    fig.tight_layout(pad=2.0)
    save_fig(fig, "fig4_role_and_tenure.png")


def make_fig5_role_burnout_heatmap(df: pd.DataFrame) -> None:
    heat = role_burnout_heatmap(df, value_col="BurnoutRiskScore")
    fig, ax = plt.subplots(figsize=(10.5, 5.6))
    sns.heatmap(
        heat,
        annot=True,
        fmt=".1f",
        cmap="YlOrRd",
        linewidths=0.6,
        linecolor="white",
        cbar_kws={"label": "Mean Burnout Risk Score (0-100)"},
        ax=ax,
    )
    ax.set_title("Burnout Risk Heatmap: Job Role x Job Level")
    ax.set_xlabel("Job Seniority Level (1 = Entry, 5 = Senior)")
    ax.set_ylabel("Job Role")
    fig.tight_layout(pad=1.6)
    save_fig(fig, "fig5_role_burnout_heatmap.png")


def make_fig6_manager_alerts(df: pd.DataFrame) -> None:
    alerts = manager_action_alerts(df, engagement_cutoff=50.0)
    act = alerts["RecommendedAction"].value_counts().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    bars = ax.barh(act.index, act.values, color=PALETTE["teal"])
    ax.set_xlim(0, act.max() * 1.25)
    ax.set_xlabel("Active Employees Flagged for Manager Action")
    ax.set_title(f"Preventive Manager Action Alerts (n = {len(alerts)} Active Staff)")
    ax.grid(axis="x", alpha=0.6)
    for bar in bars:
        w = bar.get_width()
        ax.text(w + 3, bar.get_y() + bar.get_height() / 2, f"{int(w)} ({w/len(alerts)*100:.1f}%)", va="center", fontsize=8.8)
    fig.tight_layout(pad=1.6)
    save_fig(fig, "fig6_manager_alerts.png")


def main() -> None:
    setup_style()
    df = load_engagement_data().processed
    make_fig1_engagement_overview(df)
    make_fig2_burnout_risk_tiers(df)
    make_fig3_workload_stressors(df)
    make_fig4_role_and_tenure(df)
    make_fig5_role_burnout_heatmap(df)
    make_fig6_manager_alerts(df)
    print(f"Generated 6 figures in {OUT_DIR}")


if __name__ == "__main__":
    main()
