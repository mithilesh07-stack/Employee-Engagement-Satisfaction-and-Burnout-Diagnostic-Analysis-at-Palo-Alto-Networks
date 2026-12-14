# Employee Engagement, Satisfaction & Burnout Diagnostic Analysis — Palo Alto Networks

Preventive workforce experience diagnostics, interactive **Streamlit** dashboard, empirical **Research Paper**, **Government Stakeholder Executive Summary**, and narrated walkthrough videos built for **Palo Alto Networks**.

## Project Structure

```text
Employee-Engagement-Satisfaction-and-Burnout-Diagnostic-Analysis-at-Palo-Alto-Networks/
├── app.py                                 # Live 5-module interactive Streamlit dashboard
├── requirements.txt                       # Python dependencies for local & Streamlit Cloud
├── .streamlit/config.toml                 # Executive Navy/Slate theme
├── data/
│   └── palo_alto_hr_attrition.csv         # Workforce dataset (1,470 employees, 31 fields)
├── src/
│   ├── data_loader.py                     # Scale validation, Engagement Index, Burnout Risk & Stress scoring
│   ├── kpis.py                            # Five core engagement & burnout KPIs
│   └── analytics.py                       # Burnout, workload, role/stage breakdowns & manager alerts
├── scripts/
│   ├── generate_charts.py                 # 6 publication-grade 300-DPI figures (reports/figures/)
│   ├── generate_pdfs.py                 # Research Paper PDF & Executive Summary PDF
│   └── generate_videos.py                 # Narrated HD MP4 videos via edge-tts & ffmpeg
├── reports/
│   ├── Palo_Alto_Engagement_Burnout_Research_Paper.pdf
│   ├── Palo_Alto_Engagement_Executive_Summary.pdf
│   ├── Project_Explanation_Video.mp4
│   ├── Internship_Experience_Video.mp4
│   └── figures/                           # High-resolution PNG charts
└── tests/
    └── test_analytics.py                  # Automated unit tests for validation, burnout & KPIs
```

## Five Core KPIs & Key Findings

| KPI | Observed Benchmark | Strategic Insight |
|---|---:|---|
| **Engagement Index** | **57.4 / 100** | Departed staff averaged **50.42** vs **58.79** for stayed staff (`-8.37` pts gap) |
| **Burnout Risk Score** | **29.7 / 100** | **126 High Burnout Risk** staff (`8.6%`) suffer **33.33% attrition** (**3.65x** Low Risk) |
| **Work-Life Balance Index** | **2.76 / 4.0** | `24.7%` report Low WLB (`<=2`); pairing with OverTime spikes turnover |
| **Satisfaction Stability Score** | **45.2%** | Measures cross-dimension consistency (`Job`, `Env`, `Rel`, `Involvement`) |
| **Workload Stress Indicator** | **34.7 / 100** | OverTime (`30.53%` vs `10.44%` attr.) & Frequent Travel (`24.91%` vs `8.00%`) drive strain |

## Quickstart

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/generate_charts.py
python scripts/generate_pdfs.py
streamlit run app.py
```
