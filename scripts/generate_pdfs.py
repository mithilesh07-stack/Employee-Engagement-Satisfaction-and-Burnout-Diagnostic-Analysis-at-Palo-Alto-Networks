"""Generate the Engagement & Burnout Research Paper PDF and Government Stakeholder Executive Summary PDF."""

from __future__ import annotations

from pathlib import Path
import sys

from fpdf import FPDF

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analytics import (
    burnout_risk_breakdown,
    commute_breakdown,
    department_breakdown,
    manager_action_alerts,
    overtime_breakdown,
    stayed_vs_left_comparison,
    travel_breakdown,
)
from src.data_loader import load_engagement_data
from src.kpis import compute_engagement_kpis

REPORTS_DIR = ROOT / "reports"
FIG_DIR = REPORTS_DIR / "figures"

NAVY = (15, 76, 129)
TEAL = (42, 157, 143)
SLATE = (71, 85, 105)
DARK = (15, 23, 42)
LIGHT_BG = (241, 245, 249)
BORDER = (203, 213, 225)


class ReportPDF(FPDF):
    """Clean report layout with running header and page footer."""

    def __init__(self, doc_title: str, subtitle_tag: str) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.doc_title = doc_title
        self.subtitle_tag = subtitle_tag
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(18, 18, 18)

    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "I", 8.5)
        self.set_text_color(*SLATE)
        self.cell(0, 6, f"{self.doc_title}  |  {self.subtitle_tag}", align="L")
        self.ln(2)
        self.set_draw_color(*BORDER)
        self.line(18, 15, 192, 15)
        self.ln(5)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_draw_color(*BORDER)
        self.line(18, self.get_y() - 1, 192, self.get_y() - 1)
        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(*SLATE)
        self.cell(0, 6, f"Page {self.page_no()} of {{nb}}", align="R")

    def add_cover_banner(self, title: str, subtitle: str, meta_lines: list[str]) -> None:
        self.add_page()
        self.set_fill_color(*NAVY)
        self.rect(18, 18, 174, 48, style="F")
        self.set_xy(24, 24)
        self.set_font("Helvetica", "B", 16.5)
        self.set_text_color(255, 255, 255)
        self.multi_cell(162, 7.2, title)
        self.set_x(24)
        self.set_font("Helvetica", "", 10.2)
        self.set_text_color(226, 232, 240)
        self.multi_cell(162, 5.4, subtitle)

        self.set_y(71)
        self.set_fill_color(*LIGHT_BG)
        self.set_draw_color(*BORDER)
        box_h = 8 + len(meta_lines) * 5.2
        self.rect(18, 71, 174, box_h, style="DF")
        self.set_xy(23, 74.5)
        self.set_font("Helvetica", "", 9.1)
        self.set_text_color(*DARK)
        for line in meta_lines:
            self.set_x(23)
            self.cell(164, 5.0, line, ln=1)
        self.ln(6)

    def section_heading(self, text: str) -> None:
        if self.get_y() > 250:
            self.add_page()
        self.ln(3)
        self.set_font("Helvetica", "B", 12.2)
        self.set_text_color(*NAVY)
        self.cell(0, 7, text, ln=1)
        self.set_draw_color(*TEAL)
        self.set_line_width(0.5)
        self.line(18, self.get_y(), 74, self.get_y())
        self.set_line_width(0.2)
        self.ln(3.5)

    def body_para(self, text: str) -> None:
        self.set_font("Helvetica", "", 9.9)
        self.set_text_color(*DARK)
        self.multi_cell(0, 5.1, text)
        self.ln(2.2)

    def bullet(self, lead: str, text: str) -> None:
        self.set_font("Helvetica", "B", 9.7)
        self.set_text_color(*NAVY)
        self.set_x(21)
        self.write(5.0, f"- {lead}: ")
        self.set_font("Helvetica", "", 9.7)
        self.set_text_color(*DARK)
        self.multi_cell(0, 5.0, text)
        self.ln(1.2)

    def callout(self, title: str, text: str) -> None:
        if self.get_y() > 245:
            self.add_page()
        y_start = self.get_y()
        self.set_fill_color(*LIGHT_BG)
        self.set_draw_color(*NAVY)
        self.set_xy(22, y_start + 3)
        self.set_font("Helvetica", "B", 9.8)
        self.set_text_color(*NAVY)
        self.cell(166, 5.2, title, ln=1)
        self.set_x(22)
        self.set_font("Helvetica", "", 9.4)
        self.set_text_color(*DARK)
        self.multi_cell(166, 4.9, text)
        y_end = self.get_y() + 2.5
        self.rect(18, y_start, 174, y_end - y_start, style="D")
        self.set_fill_color(*NAVY)
        self.rect(18, y_start, 2.2, y_end - y_start, style="F")
        self.set_y(y_end + 3.5)

    def add_table(self, headers: list[str], rows: list[list[str]], col_widths: list[float]) -> None:
        if self.get_y() > 235:
            self.add_page()
        self.set_font("Helvetica", "B", 8.5)
        self.set_fill_color(*NAVY)
        self.set_text_color(255, 255, 255)
        for h, w in zip(headers, col_widths):
            self.cell(w, 6.6, h, border=1, fill=True, align="C")
        self.ln()

        self.set_font("Helvetica", "", 8.3)
        self.set_text_color(*DARK)
        for idx, row in enumerate(rows):
            if self.get_y() > 268:
                self.add_page()
            fill = idx % 2 == 1
            self.set_fill_color(248, 250, 252)
            for c_idx, (val, w) in enumerate(zip(row, col_widths)):
                align = "L" if c_idx == 0 else "C"
                self.cell(w, 6.0, val, border=1, fill=fill, align=align)
            self.ln()
        self.ln(3.5)

    def add_figure(self, filename: str, caption: str, width_mm: float = 170) -> None:
        img_path = FIG_DIR / filename
        if not img_path.exists():
            return
        if self.get_y() > 175:
            self.add_page()
        x_pos = (210 - width_mm) / 2
        self.image(str(img_path), x=x_pos, w=width_mm)
        self.ln(1.5)
        self.set_font("Helvetica", "I", 8.4)
        self.set_text_color(*SLATE)
        self.multi_cell(0, 4.3, caption, align="C")
        self.ln(3.5)


def build_research_paper() -> Path:
    dataset = load_engagement_data()
    df = dataset.processed
    kpis = compute_engagement_kpis(df)
    b_df = burnout_risk_breakdown(df)
    svl_df = stayed_vs_left_comparison(df)
    dept_df = department_breakdown(df)
    alerts_df = manager_action_alerts(df, engagement_cutoff=50.0)

    pdf = ReportPDF(
        "Employee Engagement, Satisfaction & Burnout Diagnostics - Palo Alto Networks",
        "Empirical Workforce Well-Being Research Paper",
    )
    pdf.alias_nb_pages()

    pdf.add_cover_banner(
        "Employee Engagement, Satisfaction, and Burnout Diagnostic Analysis at Palo Alto Networks",
        "Preventive Workforce Experience Intelligence, Burnout Stratification, and Early-Warning Alerts",
        [
            "Client Organization: Palo Alto Networks (paloaltonetworks.com)  |  Program: Unified Mentor Data Science",
            f"Dataset Scope: {len(df):,} Employees (31 Fields)  |  Active Staff: {kpis.active_headcount:,}  |  Imputed Nulls: {dataset.imputed_nulls}",
            f"Core Finding: High Burnout Risk ({kpis.high_burnout_count} staff) drives {kpis.burnout_attrition_multiplier:.2f}x higher attrition than Low Risk",
        ],
    )

    pdf.section_heading("Abstract")
    pdf.body_para(
        f"In high-intensity cybersecurity organizations such as Palo Alto Networks, attrition rarely happens overnight; it is "
        f"preceded by sustained overtime, deteriorating work-life balance, and gradual disengagement. Analyzing {len(df):,} "
        f"employee records across 31 attributes, this study constructs a unified Engagement Index (mean {kpis.engagement_index:.1f}/100, "
        f"raw {kpis.engagement_raw_mean:.2f}/4.0), a cross-dimension Satisfaction Stability Score ({kpis.satisfaction_stability_score:.1f}%), "
        f"and a three-tier Burnout Risk stratification combining OverTime with WorkLifeBalance (<=2). Across the workforce, "
        f"{kpis.high_burnout_count} employees ({kpis.high_burnout_pct:.1f}%) sit in High Burnout Risk and experience a 33.33% "
        f"attrition rate -- {kpis.burnout_attrition_multiplier:.2f}x higher than Low Burnout Risk (9.13%). Crucially, High Burnout "
        f"Risk staff actually show higher Engagement Index (60.12 vs. 56.67), demonstrating that burnout strikes highly involved "
        f"performers first. Meanwhile, employees who departed averaged 50.42 on the Engagement Index vs. 58.79 for stayed staff "
        f"and worked overtime at more than double the rate (53.6% vs. 23.4%). Finally, early-warning Manager Action Alerts flag "
        f"{len(alerts_df):,} active employees for proactive workload relief and re-engagement."
    )

    pdf.section_heading("1. Background and Problem Statement")
    pdf.body_para(
        "Cybersecurity engineering, threat intelligence, and enterprise sales teams operate under continuous incident-response and "
        "quota pressure. When HR relies solely on lagging attrition models, interventions happen only after top performers have "
        "already disengaged and accepted external offers. Palo Alto Networks needs a preventive diagnostic layer that unifies "
        "four satisfaction dimensions, isolates burnout-prone groups, and equips managers with early-warning alerts."
    )

    pdf.section_heading("2. Methodology: Validation, Engagement Index & Burnout Scoring")
    pdf.bullet(
        "Ordinal Scale Validation & Normalization",
        "All five 1-4 ordinal scales (JobInvolvement, JobSatisfaction, EnvironmentSatisfaction, RelationshipSatisfaction, "
        "WorkLifeBalance) passed range validation (1-4) with zero missing entries. Each dimension was normalized to 0-100.",
    )
    pdf.bullet(
        "Engagement Index & Satisfaction Stability",
        "The Engagement Index averages the four involvement and satisfaction dimensions (scaled 0-100). Satisfaction Stability "
        "Score (1 - std/1.5) measures how evenly satisfied an employee is across dimensions.",
    )
    pdf.bullet(
        "Burnout Risk & Workload Stress",
        "High Burnout Risk flags OverTime = Yes AND WorkLifeBalance <= 2; Medium flags either condition; Low flags neither. "
        "Workload Stress Indicator blends OverTime (50%), BusinessTravel intensity (30%), and normalized commute distance (20%).",
    )

    pdf.section_heading("3. Five Core Diagnostic KPIs")
    kpi_rows = [
        ["Engagement Index", f"{kpis.engagement_index:.1f} / 100", f"Raw mean {kpis.engagement_raw_mean:.2f}/4.0; {kpis.low_engagement_pct:.1f}% score < 50"],
        ["Burnout Risk Score", f"{kpis.burnout_risk_score:.1f} / 100", f"{kpis.high_burnout_count} High Risk ({kpis.high_burnout_pct:.1f}%) with {kpis.burnout_attrition_multiplier:.2f}x attrition"],
        ["Work-Life Balance Index", f"{kpis.work_life_balance_index:.2f} / 4.0", f"{kpis.low_wlb_pct:.1f}% of workforce reports Low WLB (<=2)"],
        ["Satisfaction Stability Score", f"{kpis.satisfaction_stability_score:.1f}%", "Consistency across Involvement, Job, Environment & Relationship"],
        ["Workload Stress Indicator", f"{kpis.workload_stress_indicator:.1f} / 100", f"{kpis.overtime_pct:.1f}% working OverTime; Frequent Travel = 24.91% attrition"],
    ]
    pdf.add_table(["KPI", "Observed Value", "Diagnostic Meaning"], kpi_rows, [48, 32, 94])

    pdf.section_heading("4. Engagement Health & Stayed vs. Left Diagnostics")
    pdf.add_figure(
        "fig1_engagement_overview.png",
        "Figure 1: Left - Engagement Index density for Stayed vs. Left. Right - Mean 1-4 dimension scores across stayed and departed cohorts.",
    )

    svl_rows = [
        [
            str(r["AttritionLabel"]),
            str(int(r["Employees"])),
            f"{r['EngagementIndex']:.2f}",
            f"{r['JobSatisfaction']:.2f}",
            f"{r['EnvironmentSatisfaction']:.2f}",
            f"{r['WorkLifeBalance']:.2f}",
            f"{r['OverTimePct']:.1f}%",
        ]
        for _, r in svl_df.iterrows()
    ]
    pdf.add_table(["Cohort", "Staff", "Eng. Index", "Job Sat.", "Env. Sat.", "WLB", "OverTime %"], svl_rows, [24, 20, 26, 24, 24, 24, 32])

    pdf.section_heading("5. Burnout Risk & Workload Stress Drivers")
    pdf.add_figure(
        "fig2_burnout_risk_tiers.png",
        "Figure 2: Left - Burnout Risk tiers show a 3.65x attrition jump from Low (9.13%) to High (33.33%). Right - OverTime x WLB interaction.",
    )
    pdf.add_figure(
        "fig3_workload_stressors.png",
        "Figure 3: Business travel frequency (24.91% vs 8.00% attrition) and long commutes (20.67% vs 13.77%) compound workload strain.",
    )

    b_rows = [
        [
            str(r["BurnoutRiskLevel"]),
            str(int(r["Employees"])),
            f"{r['EngagementIndex']:.2f}",
            f"{r['WorkLifeBalance']:.2f}",
            f"{r['OverTimePct']:.1f}%",
            f"{r['BurnoutRiskScore']:.1f}",
            f"{r['AttritionRatePct']:.2f}%",
        ]
        for _, r in b_df.iterrows()
    ]
    pdf.add_table(["Burnout Tier", "Staff", "Eng. Index", "WLB", "OverTime %", "Risk Score", "Attrition"], b_rows, [28, 20, 26, 22, 26, 26, 26])

    pdf.section_heading("6. Role, Career Stage & Preventive Manager Alerts")
    pdf.add_figure(
        "fig4_role_and_tenure.png",
        "Figure 4: Left - Mean Burnout Risk Score across 9 Job Roles. Right - Engagement and Burnout trajectories across company tenure.",
    )
    pdf.add_figure(
        "fig5_role_burnout_heatmap.png",
        "Figure 5: Burnout Risk Heatmap by Job Role and Job Seniority Level.",
        width_mm=150,
    )
    pdf.add_figure(
        "fig6_manager_alerts.png",
        "Figure 6: Distribution of preventive Manager Action Alerts across active employees.",
        width_mm=150,
    )

    pdf.section_heading("7. Recommendations")
    pdf.bullet(
        "1. Enforce Overtime Guardrails for Low-WLB Employees",
        "Prioritize the 126 High Burnout Risk employees (33.33% attrition) with immediate workload redistribution and mandatory recovery days.",
    )
    pdf.bullet(
        "2. Introduce Travel & Hybrid Commute Relief",
        "Frequent travelers (24.91% attrition) and long-commute staff (16+ km, 20.67% attrition) benefit from travel rotation and flexible remote days.",
    )
    pdf.bullet(
        "3. Operationalize Monthly Manager Pulse Alerts",
        f"Use the Streamlit Manager Action Panel to track the {len(alerts_df):,} flagged active employees before engagement drops translate into resignations.",
    )

    out_path = REPORTS_DIR / "Palo_Alto_Engagement_Burnout_Research_Paper.pdf"
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    return out_path


def build_executive_summary() -> Path:
    df = load_engagement_data().processed
    kpis = compute_engagement_kpis(df)
    alerts_df = manager_action_alerts(df, engagement_cutoff=50.0)

    pdf = ReportPDF(
        "Executive Summary - Palo Alto Networks Engagement & Burnout Diagnostics",
        "Government & Cyber Workforce Stakeholder Briefing",
    )
    pdf.alias_nb_pages()

    pdf.add_cover_banner(
        "Executive Summary: Preventive Engagement & Burnout Governance",
        "Applying Early-Warning Well-Being Diagnostics from Palo Alto Networks to Cyber & Public-Sector Workforces",
        [
            "Prepared For: Government Workforce Policy Stakeholders, Cyber Talent Boards & HR Executives",
            f"Reference Organization: Palo Alto Networks (paloaltonetworks.com)  |  Workforce Analyzed: {len(df):,} Staff",
            "Objective: Detect burnout and engagement deterioration early to protect critical cybersecurity talent",
        ],
    )

    pdf.section_heading("1. Strategic Relevance for Government & Critical-Infrastructure Leaders")
    pdf.body_para(
        "Public-sector cyber defense teams and enterprise security leaders at Palo Alto Networks share a common challenge: "
        "replacing burned-out specialists takes months of recruiting and clearance onboarding. Waiting for exit interviews is "
        "too late. This diagnostic framework introduces preventive workforce health monitoring across 1,470 employee records."
    )
    pdf.callout(
        "Executive Takeaway: Burnout Strikes Engaged Performers First",
        f"Employees in the High Burnout Risk tier (n = {kpis.high_burnout_count}, OverTime = Yes & Work-Life Balance <= 2) "
        f"leave at 33.33% -- 3.65x the rate of Low Burnout Risk staff (9.13%). Yet their Engagement Index (60.12) is actually "
        f"higher than Low-Risk peers (56.67), proving that dedicated specialists burn out from overload before they disengage.",
    )

    pdf.section_heading("2. Five Governance KPIs at a Glance")
    kpi_rows = [
        ["Engagement Index", f"{kpis.engagement_index:.1f} / 100", "Departed staff averaged 50.42 vs 58.79 for stayed staff"],
        ["Burnout Risk Score", f"{kpis.burnout_risk_score:.1f} / 100", "3.65x attrition contrast between High and Low Burnout Risk"],
        ["Work-Life Balance Index", f"{kpis.work_life_balance_index:.2f} / 4.0", "24.7% report Low WLB (<=2), creating acute retention vulnerability"],
        ["Satisfaction Stability", f"{kpis.satisfaction_stability_score:.1f}%", "Tracks uneven satisfaction across job, environment, and relationships"],
        ["Workload Stress Indicator", f"{kpis.workload_stress_indicator:.1f} / 100", "OverTime (30.5% attr.) & Frequent Travel (24.9% attr.) drive strain"],
    ]
    pdf.add_table(["KPI", "Benchmark", "Policy & Operational Meaning"], kpi_rows, [45, 32, 97])

    pdf.add_figure(
        "fig2_burnout_risk_tiers.png",
        "Figure 1: Burnout Risk stratification and OverTime x Work-Life Balance interaction on attrition.",
        width_mm=155,
    )

    pdf.section_heading("3. Recommended 90-Day Preventive Action Plan")
    roadmap_rows = [
        ["Days 1 - 30", "Deploy Engagement & Burnout Monitor", "Launch live Streamlit KPI dashboard; baseline High Burnout Risk teams."],
        ["Days 31 - 60", "Targeted Workload Relief", f"Cap OverTime & rebalance travel for the {len(alerts_df):,} flagged active employees."],
        ["Days 61 - 90", "Manager Pulse Cadence", "Embed quarterly Satisfaction Stability & WLB check-ins into leadership reviews."],
    ]
    pdf.add_table(["Phase", "Workstream", "Deliverable & Governance Action"], roadmap_rows, [26, 50, 98])

    out_path = REPORTS_DIR / "Palo_Alto_Engagement_Executive_Summary.pdf"
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    return out_path


def main() -> None:
    p1 = build_research_paper()
    p2 = build_executive_summary()
    print(f"Generated PDFs:\n- {p1}\n- {p2}")


if __name__ == "__main__":
    main()
