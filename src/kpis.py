"""Core Key Performance Indicators (KPIs) for Engagement & Burnout Diagnostics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd


@dataclass(frozen=True)
class EngagementKPIs:
    """Structured container for the five required Engagement & Burnout KPIs."""

    headcount: int
    active_headcount: int
    attrition_rate_pct: float
    engagement_index: float
    engagement_raw_mean: float
    low_engagement_pct: float
    burnout_risk_score: float
    high_burnout_count: int
    high_burnout_pct: float
    work_life_balance_index: float
    low_wlb_pct: float
    satisfaction_stability_score: float
    workload_stress_indicator: float
    overtime_pct: float
    burnout_attrition_multiplier: Optional[float]


def compute_engagement_kpis(df: pd.DataFrame) -> EngagementKPIs:
    """Compute the five core engagement and burnout KPIs from a (possibly filtered) DataFrame."""
    if df.empty:
        return EngagementKPIs(
            headcount=0,
            active_headcount=0,
            attrition_rate_pct=0.0,
            engagement_index=0.0,
            engagement_raw_mean=0.0,
            low_engagement_pct=0.0,
            burnout_risk_score=0.0,
            high_burnout_count=0,
            high_burnout_pct=0.0,
            work_life_balance_index=0.0,
            low_wlb_pct=0.0,
            satisfaction_stability_score=0.0,
            workload_stress_indicator=0.0,
            overtime_pct=0.0,
            burnout_attrition_multiplier=None,
        )

    headcount = int(len(df))
    active_headcount = int((df["Attrition"] == 0).sum())
    attrition_rate = float(df["Attrition"].mean() * 100.0)

    eng_idx = float(df["EngagementIndex"].mean())
    eng_raw = float(df["EngagementRaw"].mean())
    low_eng_pct = float(df["LowEngagementFlag"].mean() * 100.0)

    burnout_score = float(df["BurnoutRiskScore"].mean())
    high_mask = df["BurnoutRiskLevel"] == "High"
    low_mask = df["BurnoutRiskLevel"] == "Low"
    high_cnt = int(high_mask.sum())
    high_pct = float(high_mask.mean() * 100.0)

    wlb_idx = float(df["WorkLifeBalance"].mean())
    low_wlb_pct = float((df["WorkLifeBalance"] <= 2).mean() * 100.0)
    stability = float(df["SatisfactionStabilityScore"].mean())
    stress = float(df["WorkloadStressScore"].mean())
    ot_pct = float((df["OverTime"] == "Yes").mean() * 100.0)

    multiplier: Optional[float] = None
    if high_mask.any() and low_mask.any():
        low_att = float(df.loc[low_mask, "Attrition"].mean())
        high_att = float(df.loc[high_mask, "Attrition"].mean())
        if low_att > 0:
            multiplier = round(high_att / low_att, 2)

    return EngagementKPIs(
        headcount=headcount,
        active_headcount=active_headcount,
        attrition_rate_pct=round(attrition_rate, 2),
        engagement_index=round(eng_idx, 1),
        engagement_raw_mean=round(eng_raw, 2),
        low_engagement_pct=round(low_eng_pct, 1),
        burnout_risk_score=round(burnout_score, 1),
        high_burnout_count=high_cnt,
        high_burnout_pct=round(high_pct, 1),
        work_life_balance_index=round(wlb_idx, 2),
        low_wlb_pct=round(low_wlb_pct, 1),
        satisfaction_stability_score=round(stability, 1),
        workload_stress_indicator=round(stress, 1),
        overtime_pct=round(ot_pct, 1),
        burnout_attrition_multiplier=multiplier,
    )
