"""Analytical breakdowns, correlations, burnout matrices, and manager alert generation."""

from __future__ import annotations

from typing import Dict, List

import pandas as pd
from scipy import stats

from src.data_loader import (
    BURNOUT_RISK_ORDER,
    COMMUTE_BAND_ORDER,
    ENGAGEMENT_DIMENSIONS,
    TENURE_BAND_ORDER,
    TRAVEL_ORDER,
)


def _aggregate_engagement_group(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Shared aggregation helper for engagement, burnout, and stress metrics."""
    if df.empty:
        return pd.DataFrame()
    return (
        df.groupby(group_col, as_index=False)
        .agg(
            Employees=("EmployeeID", "count"),
            ActiveEmployees=("Attrition", lambda s: int((s == 0).sum())),
            EngagementIndex=("EngagementIndex", lambda s: round(float(s.mean()), 2)),
            WorkLifeBalance=("WorkLifeBalance", lambda s: round(float(s.mean()), 2)),
            SatisfactionStability=("SatisfactionStabilityScore", lambda s: round(float(s.mean()), 1)),
            BurnoutRiskScore=("BurnoutRiskScore", lambda s: round(float(s.mean()), 1)),
            HighBurnoutPct=("BurnoutRiskLevel", lambda s: round(float((s == "High").mean() * 100.0), 1)),
            OverTimePct=("OverTimeFlag", lambda s: round(float(s.mean() * 100.0), 1)),
            WorkloadStress=("WorkloadStressScore", lambda s: round(float(s.mean()), 1)),
            AttritionRatePct=("Attrition", lambda s: round(float(s.mean() * 100.0), 2)),
        )
    )


def burnout_risk_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Compare Low, Medium, and High Burnout Risk cohorts."""
    out = _aggregate_engagement_group(df, "BurnoutRiskLevel")
    if out.empty:
        return out
    out["BurnoutRiskLevel"] = pd.Categorical(
        out["BurnoutRiskLevel"], categories=BURNOUT_RISK_ORDER, ordered=True
    )
    return out.sort_values("BurnoutRiskLevel").reset_index(drop=True)


def overtime_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Compare OverTime Yes vs No employees."""
    return _aggregate_engagement_group(df, "OverTime").sort_values("OverTime").reset_index(drop=True)


def travel_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Compare engagement and stress across BusinessTravel categories."""
    out = _aggregate_engagement_group(df, "BusinessTravel")
    if out.empty:
        return out
    out["BusinessTravel"] = pd.Categorical(
        out["BusinessTravel"], categories=TRAVEL_ORDER, ordered=True
    )
    return out.sort_values("BusinessTravel").reset_index(drop=True)


def commute_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Compare engagement and attrition across commute distance bands."""
    out = _aggregate_engagement_group(df, "CommuteBand")
    if out.empty:
        return out
    out["CommuteBand"] = pd.Categorical(
        out["CommuteBand"], categories=COMMUTE_BAND_ORDER, ordered=True
    )
    return out.sort_values("CommuteBand").reset_index(drop=True)


def department_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize engagement and burnout across Departments."""
    return _aggregate_engagement_group(df, "Department").sort_values("BurnoutRiskScore", ascending=False).reset_index(drop=True)


def role_engagement_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize engagement, burnout, and stress across JobRoles."""
    return _aggregate_engagement_group(df, "JobRole").sort_values("BurnoutRiskScore", ascending=False).reset_index(drop=True)


def job_level_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize engagement and burnout across JobLevels 1-5."""
    return _aggregate_engagement_group(df, "JobLevel").sort_values("JobLevel").reset_index(drop=True)


def tenure_engagement_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize engagement and burnout across company tenure bands."""
    out = _aggregate_engagement_group(df, "TenureBand")
    if out.empty:
        return out
    out["TenureBand"] = pd.Categorical(
        out["TenureBand"], categories=TENURE_BAND_ORDER, ordered=True
    )
    return out.sort_values("TenureBand").reset_index(drop=True)


def role_tenure_engagement_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize engagement across YearsInCurrentRole bands (stagnation-linked disengagement)."""
    out = _aggregate_engagement_group(df, "RoleTenureBand")
    if out.empty:
        return out
    out["RoleTenureBand"] = pd.Categorical(
        out["RoleTenureBand"], categories=TENURE_BAND_ORDER, ordered=True
    )
    return out.sort_values("RoleTenureBand").reset_index(drop=True)


def stayed_vs_left_comparison(df: pd.DataFrame) -> pd.DataFrame:
    """Contextual comparison of engagement dimensions between Stayed and Left cohorts."""
    if df.empty:
        return pd.DataFrame()
    return (
        df.groupby("AttritionLabel", as_index=False)
        .agg(
            Employees=("EmployeeID", "count"),
            EngagementIndex=("EngagementIndex", lambda s: round(float(s.mean()), 2)),
            JobSatisfaction=("JobSatisfaction", lambda s: round(float(s.mean()), 2)),
            EnvironmentSatisfaction=("EnvironmentSatisfaction", lambda s: round(float(s.mean()), 2)),
            JobInvolvement=("JobInvolvement", lambda s: round(float(s.mean()), 2)),
            RelationshipSatisfaction=("RelationshipSatisfaction", lambda s: round(float(s.mean()), 2)),
            WorkLifeBalance=("WorkLifeBalance", lambda s: round(float(s.mean()), 2)),
            SatisfactionStability=("SatisfactionStabilityScore", lambda s: round(float(s.mean()), 1)),
            OverTimePct=("OverTimeFlag", lambda s: round(float(s.mean() * 100.0), 1)),
            BurnoutRiskScore=("BurnoutRiskScore", lambda s: round(float(s.mean()), 1)),
        )
        .sort_values("AttritionLabel", ascending=False)
        .reset_index(drop=True)
    )


def role_burnout_heatmap(df: pd.DataFrame, value_col: str = "BurnoutRiskScore") -> pd.DataFrame:
    """Pivot table of mean BurnoutRiskScore (or EngagementIndex) by JobRole x JobLevel."""
    if df.empty:
        return pd.DataFrame()
    return df.pivot_table(
        index="JobRole",
        columns="JobLevel",
        values=value_col,
        aggfunc="mean",
    ).round(1)


def compute_engagement_correlations(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Pearson and Spearman correlations for engagement, burnout, and attrition."""
    if len(df) < 5:
        return pd.DataFrame()

    pairs = [
        ("EngagementIndex", "Attrition"),
        ("BurnoutRiskScore", "Attrition"),
        ("OverTimeFlag", "Attrition"),
        ("WorkloadStressScore", "Attrition"),
        ("WorkLifeBalance", "Attrition"),
        ("JobSatisfaction", "Attrition"),
        ("YearsInCurrentRole", "EngagementIndex"),
        ("YearsSinceLastPromotion", "EngagementIndex"),
    ]
    rows: List[Dict[str, object]] = []
    for x_col, y_col in pairs:
        if df[x_col].nunique() < 2 or df[y_col].nunique() < 2:
            continue
        r_val, p_val = stats.pearsonr(df[x_col], df[y_col])
        rho_val, sp_p = stats.spearmanr(df[x_col], df[y_col])
        rows.append(
            {
                "Metric X": x_col,
                "Metric Y": y_col,
                "Pearson r": round(float(r_val), 4),
                "Pearson p-value": round(float(p_val), 4),
                "Spearman rho": round(float(rho_val), 4),
                "Spearman p-value": round(float(sp_p), 4),
            }
        )
    return pd.DataFrame(rows)


def _recommend_manager_action(row: pd.Series) -> str:
    if row["BurnoutRiskLevel"] == "High" and row["EngagementIndex"] < 50.0:
        return "Urgent Workload Relief & 1:1 Check-in"
    if row["BurnoutRiskLevel"] == "High":
        return "Overtime Cap & Work-Life Rebalance"
    if row["EngagementIndex"] < 50.0 and row["YearsSinceLastPromotion"] >= 3:
        return "Career Re-engagement & Growth Plan"
    if row["EngagementIndex"] < 50.0:
        return "Role Satisfaction & Environment Audit"
    if row["BusinessTravel"] == "Travel_Frequently" and row["WorkLifeBalance"] <= 2:
        return "Travel Rotation & Recovery Schedule"
    return "Preventive Pulse Check"


def manager_action_alerts(df: pd.DataFrame, engagement_cutoff: float = 50.0) -> pd.DataFrame:
    """Return active employees triggering low-engagement or high-burnout manager alerts."""
    active = df[df["Attrition"] == 0].copy()
    if active.empty:
        return active

    alert_mask = (
        (active["BurnoutRiskLevel"] == "High")
        | (active["EngagementIndex"] < engagement_cutoff)
    )
    alerts = active.loc[alert_mask].copy()
    if alerts.empty:
        return alerts

    alerts["RecommendedAction"] = alerts.apply(_recommend_manager_action, axis=1)
    # Priority score: high burnout + low engagement
    alerts["AlertPriorityScore"] = (
        0.55 * alerts["BurnoutRiskScore"]
        + 0.45 * (100.0 - alerts["EngagementIndex"])
    ).round(1)

    return alerts.sort_values("AlertPriorityScore", ascending=False).reset_index(drop=True)
