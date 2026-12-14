"""Data validation, ordinal normalization, engagement indexing, and burnout risk tagging."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_PATH = ROOT_DIR / "data" / "palo_alto_hr_attrition.csv"

ENGAGEMENT_DIMENSIONS: List[str] = [
    "JobInvolvement",
    "JobSatisfaction",
    "EnvironmentSatisfaction",
    "RelationshipSatisfaction",
]

ORDINAL_COLUMNS: List[str] = ENGAGEMENT_DIMENSIONS + ["WorkLifeBalance"]

REQUIRED_COLUMNS: List[str] = [
    "Age",
    "Attrition",
    "BusinessTravel",
    "Department",
    "DistanceFromHome",
    "Education",
    "EducationField",
    "EnvironmentSatisfaction",
    "Gender",
    "JobInvolvement",
    "JobLevel",
    "JobRole",
    "JobSatisfaction",
    "MaritalStatus",
    "MonthlyIncome",
    "OverTime",
    "PercentSalaryHike",
    "PerformanceRating",
    "RelationshipSatisfaction",
    "StockOptionLevel",
    "TotalWorkingYears",
    "TrainingTimesLastYear",
    "WorkLifeBalance",
    "YearsAtCompany",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "YearsWithCurrManager",
]

BURNOUT_RISK_ORDER: List[str] = ["Low", "Medium", "High"]
TRAVEL_ORDER: List[str] = ["Non-Travel", "Travel_Rarely", "Travel_Frequently"]
COMMUTE_BAND_ORDER: List[str] = ["Short (1-5 km)", "Medium (6-15 km)", "Long (16+ km)"]
TENURE_BAND_ORDER: List[str] = ["0-2 yrs", "3-5 yrs", "6-10 yrs", "11+ yrs"]

TRAVEL_WEIGHTS: Dict[str, float] = {
    "Non-Travel": 0.0,
    "Travel_Rarely": 0.45,
    "Travel_Frequently": 1.0,
}


@dataclass(frozen=True)
class EngagementDataset:
    """Validated HR dataset with normalized engagement, burnout, and workload features."""

    raw: pd.DataFrame
    processed: pd.DataFrame
    imputed_nulls: int


def _validate_and_impute_ordinals(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Validate 1-4 ordinal scales and median-impute any missing satisfaction entries."""
    out = df.copy()
    imputed_count = 0
    for col in ORDINAL_COLUMNS:
        nulls = int(out[col].isna().sum())
        if nulls > 0:
            out[col] = out[col].fillna(float(out[col].median()))
            imputed_count += nulls
        invalid = out[(out[col] < 1) | (out[col] > 4)]
        if not invalid.empty:
            raise ValueError(f"Column {col} contains values outside ordinal 1-4 scale.")
    return out, imputed_count


def _build_engagement_and_burnout_features(df: pd.DataFrame) -> pd.DataFrame:
    """Construct Engagement Index, Burnout Risk, Stability, and Workload Stress scores."""
    out = df.copy()
    out.insert(0, "EmployeeID", [f"PAN-{i + 1:04d}" for i in range(len(out))])

    # Normalized 0-100 individual satisfaction dimensions
    for col in ORDINAL_COLUMNS:
        out[f"{col}Norm"] = ((out[col] - 1.0) / 3.0 * 100.0).round(2)

    # Composite Engagement Index (mean of JobInvolvement, JobSat, EnvSat, RelSat)
    out["EngagementRaw"] = out[ENGAGEMENT_DIMENSIONS].mean(axis=1).round(3)
    out["EngagementIndex"] = ((out["EngagementRaw"] - 1.0) / 3.0 * 100.0).round(2)
    eng_std = float(out["EngagementIndex"].std(ddof=1)) or 1.0
    out["EngagementZScore"] = (
        (out["EngagementIndex"] - float(out["EngagementIndex"].mean())) / eng_std
    ).round(3)

    # Satisfaction Stability Score: 1 - (row std / 1.5) scaled 0-100% (max std on 1..4 is 1.5)
    row_std = out[ENGAGEMENT_DIMENSIONS].std(axis=1, ddof=0)
    out["SatisfactionStabilityScore"] = (
        (1.0 - (row_std / 1.5)) * 100.0
    ).clip(0.0, 100.0).round(2)

    # Workload Stress Indicator (0-100): OverTime (50%) + Travel Intensity (30%) + Commute (20%)
    ot_flag = (out["OverTime"] == "Yes").astype(float)
    travel_score = out["BusinessTravel"].map(TRAVEL_WEIGHTS).fillna(0.45)
    commute_norm = (out["DistanceFromHome"] / 29.0).clip(0.0, 1.0)
    out["WorkloadStressScore"] = (
        (0.50 * ot_flag + 0.30 * travel_score + 0.20 * commute_norm) * 100.0
    ).round(2)

    # Burnout Risk Identification: OverTime = Yes & WorkLifeBalance <= 2
    out["BurnoutRiskLevel"] = np.where(
        (out["OverTime"] == "Yes") & (out["WorkLifeBalance"] <= 2),
        "High",
        np.where(
            (out["OverTime"] == "Yes") | (out["WorkLifeBalance"] <= 2),
            "Medium",
            "Low",
        ),
    )

    # Continuous Burnout Risk Score (0-100)
    wlb_deficit = ((4.0 - out["WorkLifeBalance"]) / 3.0).clip(0.0, 1.0)
    out["BurnoutRiskScore"] = (
        (0.45 * ot_flag + 0.40 * wlb_deficit + 0.15 * travel_score) * 100.0
    ).round(2)

    out["CommuteBand"] = pd.cut(
        out["DistanceFromHome"],
        bins=[0, 5, 15, 100],
        labels=COMMUTE_BAND_ORDER,
    ).astype(str)

    out["TenureBand"] = pd.cut(
        out["YearsAtCompany"],
        bins=[-0.1, 2.0, 5.0, 10.0, 100.0],
        labels=TENURE_BAND_ORDER,
    ).astype(str)

    out["RoleTenureBand"] = pd.cut(
        out["YearsInCurrentRole"],
        bins=[-0.1, 2.0, 5.0, 10.0, 100.0],
        labels=TENURE_BAND_ORDER,
    ).astype(str)

    out["LowEngagementFlag"] = out["EngagementIndex"] < 50.0
    out["AttritionLabel"] = np.where(out["Attrition"] == 1, "Left", "Stayed")
    out["OverTimeFlag"] = ot_flag.astype(int)

    return out


def load_engagement_data(
    data_path: Path | str = DEFAULT_DATA_PATH,
) -> EngagementDataset:
    """Load, validate, and normalize the Palo Alto Networks engagement dataset."""
    path = Path(data_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")

    raw = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError(f"Missing required dataset columns: {missing}")

    validated, imputed = _validate_and_impute_ordinals(raw)
    processed = _build_engagement_and_burnout_features(validated)
    return EngagementDataset(raw=raw, processed=processed, imputed_nulls=imputed)
