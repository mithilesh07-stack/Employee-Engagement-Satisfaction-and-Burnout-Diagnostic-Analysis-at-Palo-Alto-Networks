"""Palo Alto Networks Employee Engagement, Satisfaction & Burnout Diagnostics Dashboard."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analytics import (
    burnout_risk_breakdown,
    commute_breakdown,
    compute_engagement_correlations,
    department_breakdown,
    job_level_breakdown,
    manager_action_alerts,
    overtime_breakdown,
    role_burnout_heatmap,
    role_engagement_breakdown,
    role_tenure_engagement_breakdown,
    stayed_vs_left_comparison,
    tenure_engagement_breakdown,
    travel_breakdown,
)
from src.data_loader import ENGAGEMENT_DIMENSIONS, load_engagement_data
from src.kpis import compute_engagement_kpis

REPORTS_DIR = ROOT / "reports"

BURNOUT_COLORS = {
    "Low": "#2A9D8F",
    "Medium": "#E9A03B",
    "High": "#C0392B",
}

st.set_page_config(
    page_title="Palo Alto Networks | Engagement & Burnout Diagnostics",
    page_icon=":shield:",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #0F4C81;
        border-radius: 8px;
        padding: 14px 16px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        min-height: 118px;
    }
    .kpi-label {
        font-size: 0.75rem;
        font-weight: 700;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .kpi-value {
        font-size: 1.50rem;
        font-weight: 700;
        color: #0F172A;
        margin-top: 4px;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.77rem;
        color: #64748B;
        margin-top: 5px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def get_data():
    return load_engagement_data()


def render_kpi_card(label: str, value: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    dataset = get_data()
    df = dataset.processed

    st.title("Employee Engagement, Satisfaction & Burnout Diagnostics — Palo Alto Networks")
    st.caption(
        "Preventive workforce experience intelligence: unified Engagement Index, OverTime & Work-Life Balance "
        "burnout stratification, workload stressors, and early-warning manager action alerts across 1,470 employees."
    )

    # ------------------------------------------------------------------
    # Sidebar Controls (Department, Role, Overtime, Engagement Slider, Tenure)
    # ------------------------------------------------------------------
    st.sidebar.header("Diagnostic Filters")

    all_depts = sorted(df["Department"].unique().tolist())
    selected_depts = st.sidebar.multiselect("Department", options=all_depts, default=all_depts)

    role_pool = sorted(df.loc[df["Department"].isin(selected_depts), "JobRole"].unique().tolist())
    selected_roles = st.sidebar.multiselect("Job Role", options=role_pool, default=role_pool)

    overtime_filter = st.sidebar.radio(
        "Overtime Filter",
        options=["All Employees", "Overtime Only (Yes)", "No Overtime (No)"],
        index=0,
    )

    min_tenure = int(df["YearsAtCompany"].min())
    max_tenure = int(df["YearsAtCompany"].max())
    tenure_range = st.sidebar.slider(
        "Company Tenure Range (Years)",
        min_value=min_tenure,
        max_value=max_tenure,
        value=(min_tenure, max_tenure),
    )

    eng_threshold = st.sidebar.slider(
        "Low-Engagement Alert Threshold (0-100)",
        min_value=20.0,
        max_value=80.0,
        value=50.0,
        step=2.5,
        help="Active employees below this Engagement Index trigger Manager Action alerts.",
    )

    active_only = st.sidebar.toggle(
        "Active employees only (Attrition = 0)",
        value=False,
        help="Focus exclusively on current active staff (1,233 total) or include historical departures.",
    )

    filtered = df[
        df["Department"].isin(selected_depts)
        & df["JobRole"].isin(selected_roles)
        & (df["YearsAtCompany"] >= tenure_range[0])
        & (df["YearsAtCompany"] <= tenure_range[1])
    ].copy()

    if overtime_filter == "Overtime Only (Yes)":
        filtered = filtered[filtered["OverTime"] == "Yes"].copy()
    elif overtime_filter == "No Overtime (No)":
        filtered = filtered[filtered["OverTime"] == "No"].copy()

    if active_only:
        filtered = filtered[filtered["Attrition"] == 0].copy()

    if filtered.empty:
        st.warning("No records match the current sidebar filters. Adjust your selections.")
        return

    kpis = compute_engagement_kpis(filtered)

    # ------------------------------------------------------------------
    # Top KPI Row (5 Required KPIs)
    # ------------------------------------------------------------------
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card(
            "Engagement Index",
            f"{kpis.engagement_index:.1f} / 100",
            f"Raw mean {kpis.engagement_raw_mean:.2f}/4.0 | {kpis.low_engagement_pct:.1f}% < 50",
        )
    with c2:
        mult_txt = f"{kpis.burnout_attrition_multiplier:.2f}x attr." if kpis.burnout_attrition_multiplier else "Risk tier"
        render_kpi_card(
            "Burnout Risk Score",
            f"{kpis.burnout_risk_score:.1f} / 100",
            f"{kpis.high_burnout_count} High Risk ({kpis.high_burnout_pct:.1f}%) | {mult_txt}",
        )
    with c3:
        render_kpi_card(
            "Work-Life Balance Index",
            f"{kpis.work_life_balance_index:.2f} / 4.0",
            f"{kpis.low_wlb_pct:.1f}% report Low WLB (<=2)",
        )
    with c4:
        render_kpi_card(
            "Satisfaction Stability Score",
            f"{kpis.satisfaction_stability_score:.1f}%",
            "Cross-dimension consistency (Involvement, Job, Env, Rel)",
        )
    with c5:
        render_kpi_card(
            "Workload Stress Indicator",
            f"{kpis.workload_stress_indicator:.1f} / 100",
            f"{kpis.overtime_pct:.1f}% working OverTime (n={kpis.headcount:,})",
        )

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    # ------------------------------------------------------------------
    # Five Dashboard Tabs
    # ------------------------------------------------------------------
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Engagement Health Overview",
            "Burnout Risk Dashboard",
            "Role & Career Stage Analysis",
            "Manager Action Panel",
            "Executive Summary & Reports",
        ]
    )

    # TAB 1: Engagement Health Overview
    with tab1:
        st.subheader("Organization-Wide Engagement Health & Satisfaction Distributions")
        col_l, col_r = st.columns([1.15, 1.0])

        with col_l:
            fig_hist = px.histogram(
                filtered,
                x="EngagementIndex",
                color="AttritionLabel",
                nbins=16,
                barmode="overlay",
                color_discrete_map={"Stayed": "#0F4C81", "Left": "#C0392B"},
                title="Engagement Index Distribution (0-100): Stayed vs. Left",
                labels={"EngagementIndex": "Engagement Index (0-100)", "AttritionLabel": "Status"},
            )
            fig_hist.add_vline(x=eng_threshold, line_dash="dash", line_color="#E9A03B", annotation_text=f"Alert Cutoff ({eng_threshold:.0f})")
            fig_hist.update_layout(height=410)
            st.plotly_chart(fig_hist, width="stretch")

        with col_r:
            dim_means = pd.DataFrame(
                [
                    {
                        "Dimension": col.replace("Satisfaction", " Sat.").replace("JobInvolvement", "Job Involvement"),
                        "MeanScore": round(float(filtered[col].mean()), 2),
                        "LowSharePct": round(float((filtered[col] <= 2).mean() * 100.0), 1),
                    }
                    for col in ENGAGEMENT_DIMENSIONS + ["WorkLifeBalance"]
                ]
            )
            fig_dim = px.bar(
                dim_means,
                x="MeanScore",
                y="Dimension",
                orientation="h",
                color="LowSharePct",
                color_continuous_scale="YlOrRd",
                text=dim_means.apply(lambda r: f"{r['MeanScore']:.2f}/4.0 ({r['LowSharePct']:.1f}% low)", axis=1),
                title="Mean Ordinal Score & Low-Rating Share (<=2) by Dimension",
                labels={"MeanScore": "Mean Rating (1-4)", "Dimension": ""},
            )
            fig_dim.update_xaxes(range=[0, 4.4])
            fig_dim.update_traces(textposition="outside")
            fig_dim.update_layout(height=410)
            st.plotly_chart(fig_dim, width="stretch")

        st.markdown("#### Contextual Comparison: Employees Who Stayed vs. Left")
        st.dataframe(stayed_vs_left_comparison(filtered), width="stretch", hide_index=True)

    # TAB 2: Burnout Risk Dashboard
    with tab2:
        st.subheader("Burnout Risk Stratification & Workload Stress Drivers")
        b_df = burnout_risk_breakdown(filtered)
        col_a, col_b = st.columns(2)

        with col_a:
            fig_burn = px.bar(
                b_df,
                x="BurnoutRiskLevel",
                y="Employees",
                color="BurnoutRiskLevel",
                color_discrete_map=BURNOUT_COLORS,
                text=b_df.apply(
                    lambda r: f"{int(r['Employees'])} staff\n(Attr {r['AttritionRatePct']:.1f}%)",
                    axis=1,
                ),
                title="Burnout Risk Tiers (OverTime + Low WLB) & Attrition Rate",
                labels={"BurnoutRiskLevel": "Burnout Risk Tier", "Employees": "Headcount"},
            )
            fig_burn.update_traces(textposition="outside")
            fig_burn.update_layout(showlegend=False, height=410)
            st.plotly_chart(fig_burn, width="stretch")

        with col_b:
            ot_wlb = (
                filtered.groupby(["WorkLifeBalance", "OverTime"], as_index=False)
                .agg(
                    Employees=("EmployeeID", "count"),
                    AttritionRatePct=("Attrition", lambda s: round(float(s.mean() * 100.0), 1)),
                )
            )
            fig_wlb = px.bar(
                ot_wlb,
                x="WorkLifeBalance",
                y="AttritionRatePct",
                color="OverTime",
                barmode="group",
                color_discrete_map={"No": "#2A9D8F", "Yes": "#C0392B"},
                text=ot_wlb["AttritionRatePct"].map(lambda v: f"{v:.1f}%"),
                title="OverTime x Work-Life Balance Interaction on Attrition",
                labels={"WorkLifeBalance": "Work-Life Balance (1 = Poor, 4 = Excellent)", "AttritionRatePct": "Attrition Rate (%)"},
            )
            fig_wlb.update_traces(textposition="outside")
            fig_wlb.update_layout(height=410)
            st.plotly_chart(fig_wlb, width="stretch")

        st.markdown("#### Workload Stressors: OverTime, Business Travel & Commute Distance")
        w1, w2, w3 = st.columns(3)
        with w1:
            st.markdown("**OverTime Impact**")
            st.dataframe(overtime_breakdown(filtered), width="stretch", hide_index=True)
        with w2:
            st.markdown("**Business Travel Impact**")
            st.dataframe(travel_breakdown(filtered), width="stretch", hide_index=True)
        with w3:
            st.markdown("**Commute Distance Impact**")
            st.dataframe(commute_breakdown(filtered), width="stretch", hide_index=True)

    # TAB 3: Role & Career Stage Analysis
    with tab3:
        st.subheader("Engagement & Burnout by Job Role, Seniority Level & Tenure")
        r_l, r_r = st.columns(2)

        with r_l:
            role_df = role_engagement_breakdown(filtered).sort_values("BurnoutRiskScore", ascending=True)
            fig_role = px.bar(
                role_df,
                x="BurnoutRiskScore",
                y="JobRole",
                orientation="h",
                color="EngagementIndex",
                color_continuous_scale="Teal",
                text=role_df.apply(lambda r: f"{r['BurnoutRiskScore']:.1f} (Eng {r['EngagementIndex']:.1f})", axis=1),
                title="Mean Burnout Risk Score & Engagement Index by Job Role",
                labels={"BurnoutRiskScore": "Mean Burnout Risk Score (0-100)", "JobRole": ""},
            )
            fig_role.update_traces(textposition="outside")
            fig_role.update_layout(height=420)
            st.plotly_chart(fig_role, width="stretch")

        with r_r:
            ten_df = tenure_engagement_breakdown(filtered)
            role_ten_df = role_tenure_engagement_breakdown(filtered)
            fig_ten = go.Figure()
            if not ten_df.empty:
                fig_ten.add_trace(
                    go.Scatter(
                        x=ten_df["TenureBand"].astype(str),
                        y=ten_df["EngagementIndex"],
                        mode="lines+markers",
                        name="Company Tenure Band",
                        line=dict(color="#0F4C81", width=3),
                    )
                )
            if not role_ten_df.empty:
                fig_ten.add_trace(
                    go.Scatter(
                        x=role_ten_df["RoleTenureBand"].astype(str),
                        y=role_ten_df["EngagementIndex"],
                        mode="lines+markers",
                        name="Years in Current Role Band",
                        line=dict(color="#E9A03B", width=3, dash="dash"),
                    )
                )
            fig_ten.update_layout(
                title="Career-Stage Engagement Trends: Company Tenure vs. Time in Role",
                xaxis_title="Tenure Band",
                yaxis_title="Mean Engagement Index (0-100)",
                height=420,
            )
            st.plotly_chart(fig_ten, width="stretch")

        st.markdown("#### Job Role x Job Level Burnout Risk Heatmap")
        heat_df = role_burnout_heatmap(filtered, value_col="BurnoutRiskScore")
        if not heat_df.empty:
            fig_heat = go.Figure(
                data=go.Heatmap(
                    z=heat_df.values,
                    x=[f"Level {c}" for c in heat_df.columns],
                    y=heat_df.index.tolist(),
                    colorscale="YlOrRd",
                    text=heat_df.values,
                    texttemplate="%{text:.1f}",
                    colorbar=dict(title="Burnout Score"),
                )
            )
            fig_heat.update_layout(height=410, xaxis_title="Job Level", yaxis_title="Job Role")
            st.plotly_chart(fig_heat, width="stretch")

        d1, d2 = st.columns(2)
        with d1:
            st.markdown("**Department Summary**")
            st.dataframe(department_breakdown(filtered), width="stretch", hide_index=True)
        with d2:
            st.markdown("**Job Level Summary**")
            st.dataframe(job_level_breakdown(filtered), width="stretch", hide_index=True)

    # TAB 4: Manager Action Panel
    with tab4:
        st.subheader("Preventive Manager Action Panel (Active Workforce Alerts)")
        alerts_df = manager_action_alerts(filtered, engagement_cutoff=eng_threshold)
        if alerts_df.empty:
            st.success("No active employees trigger High Burnout or Low Engagement alerts under current filters.")
        else:
            st.info(
                f"**{len(alerts_df):,} active employees** trigger early-warning alerts "
                f"(High Burnout Risk or Engagement Index < {eng_threshold:.0f})."
            )
            act_counts = (
                alerts_df.groupby("RecommendedAction", as_index=False)
                .agg(Employees=("EmployeeID", "count"), AvgPriority=("AlertPriorityScore", "mean"))
                .sort_values("Employees", ascending=True)
            )
            fig_act = px.bar(
                act_counts,
                x="Employees",
                y="RecommendedAction",
                orientation="h",
                color="AvgPriority",
                color_continuous_scale="OrRd",
                text="Employees",
                title="Priority Manager Interventions by Action Category",
                labels={"Employees": "Active Employees Flagged", "RecommendedAction": ""},
            )
            fig_act.update_traces(textposition="outside")
            fig_act.update_layout(height=360)
            st.plotly_chart(fig_act, width="stretch")

            cols_show = [
                "EmployeeID",
                "Department",
                "JobRole",
                "JobLevel",
                "OverTime",
                "WorkLifeBalance",
                "BusinessTravel",
                "EngagementIndex",
                "SatisfactionStabilityScore",
                "BurnoutRiskLevel",
                "BurnoutRiskScore",
                "AlertPriorityScore",
                "RecommendedAction",
            ]
            st.dataframe(alerts_df[cols_show].head(150), width="stretch", hide_index=True)
            st.download_button(
                "Download Manager Action Alert List (CSV)",
                data=alerts_df[cols_show].to_csv(index=False).encode("utf-8"),
                file_name="palo_alto_manager_burnout_alerts.csv",
                mime="text/csv",
            )

    # TAB 5: Executive Summary & Reports
    with tab5:
        st.subheader("Statistical Evidence & Deliverable Reports")
        st.dataframe(compute_engagement_correlations(filtered), width="stretch", hide_index=True)

        r1, r2 = st.columns(2)
        research_pdf = REPORTS_DIR / "Palo_Alto_Engagement_Burnout_Research_Paper.pdf"
        exec_pdf = REPORTS_DIR / "Palo_Alto_Engagement_Executive_Summary.pdf"
        with r1:
            if research_pdf.exists():
                st.download_button(
                    "Download Full Research Paper (PDF)",
                    data=research_pdf.read_bytes(),
                    file_name=research_pdf.name,
                    mime="application/pdf",
                )
            else:
                st.info("Run `python scripts/generate_pdfs.py` to generate the Research Paper PDF.")
        with r2:
            if exec_pdf.exists():
                st.download_button(
                    "Download Government Stakeholder Executive Summary (PDF)",
                    data=exec_pdf.read_bytes(),
                    file_name=exec_pdf.name,
                    mime="application/pdf",
                )
            else:
                st.info("Run `python scripts/generate_pdfs.py` to generate the Executive Summary PDF.")


if __name__ == "__main__":
    main()
