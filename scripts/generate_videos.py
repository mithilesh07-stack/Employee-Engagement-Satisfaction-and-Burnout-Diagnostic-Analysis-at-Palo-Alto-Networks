"""Generate narrated HD MP4 presentation videos with edge-tts AI audio and project visuals."""

from __future__ import annotations

import asyncio
from pathlib import Path
import shutil
import subprocess
from typing import List, Optional, Tuple

import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT / "reports"
FIG_DIR = REPORTS_DIR / "figures"
TMP_DIR = REPORTS_DIR / "tmp_video"

W, H = 1920, 1080
NAVY = (15, 76, 129)
TEAL = (42, 157, 143)
DARK = (15, 23, 42)
SLATE = (71, 85, 105)
BG = (248, 250, 252)
WHITE = (255, 255, 255)
BORDER = (203, 213, 225)

VOICE = "en-US-AndrewNeural"


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
    for word in words:
        test = f"{cur} {word}".strip()
        if draw.textlength(test, font=font) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def render_slide(
    out_path: Path,
    tag: str,
    title: str,
    bullets: List[str],
    chart_file: Optional[str] = None,
    kpi_badges: Optional[List[Tuple[str, str]]] = None,
) -> None:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, W, 130], fill=NAVY)
    draw.rectangle([0, 130, W, 138], fill=TEAL)

    f_tag = load_font(24, bold=True)
    f_title = load_font(42, bold=True)
    f_body = load_font(30, bold=False)
    f_kpi_lbl = load_font(21, bold=True)
    f_kpi_val = load_font(34, bold=True)
    f_foot = load_font(22, bold=False)

    draw.text((70, 22), tag.upper(), fill=(167, 243, 208), font=f_tag)
    draw.text((70, 58), title, fill=WHITE, font=f_title)

    has_chart = chart_file is not None and (FIG_DIR / chart_file).exists()
    text_max_w = 780 if has_chart else 1740

    y = 185
    if kpi_badges:
        card_w = (1780 - (len(kpi_badges) - 1) * 24) // len(kpi_badges)
        for idx, (lbl, val) in enumerate(kpi_badges):
            cx = 70 + idx * (card_w + 24)
            draw.rounded_rectangle([cx, y, cx + card_w, y + 135], radius=14, fill=WHITE, outline=BORDER, width=2)
            draw.rectangle([cx, y, cx + 10, y + 135], fill=TEAL)
            draw.text((cx + 26, y + 22), lbl, fill=SLATE, font=f_kpi_lbl)
            draw.text((cx + 26, y + 62), val, fill=NAVY, font=f_kpi_val)
        y += 175

    for b in bullets:
        draw.ellipse([72, y + 14, 86, y + 28], fill=TEAL)
        lines = wrap_text(draw, b, f_body, text_max_w)
        for line in lines:
            draw.text((108, y), line, fill=DARK, font=f_body)
            y += 42
        y += 22

    if has_chart and chart_file is not None:
        chart_img = Image.open(FIG_DIR / chart_file).convert("RGB")
        box_x, box_y, box_w, box_h = 910, 180, 940, 770
        draw.rounded_rectangle([box_x, box_y, box_x + box_w, box_y + box_h], radius=16, fill=WHITE, outline=BORDER, width=2)
        chart_img.thumbnail((box_w - 40, box_h - 40), Image.Resampling.LANCZOS)
        px = box_x + (box_w - chart_img.width) // 2
        py = box_y + (box_h - chart_img.height) // 2
        img.paste(chart_img, (px, py))

    draw.line([70, H - 65, W - 70, H - 65], fill=BORDER, width=2)
    draw.text(
        (70, H - 48),
        "Palo Alto Networks Engagement, Satisfaction & Burnout Diagnostics  |  Preventive Workforce Intelligence",
        fill=SLATE,
        font=f_foot,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


async def synth_audio(text: str, mp3_path: Path) -> None:
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    comm = edge_tts.Communicate(text=text, voice=VOICE, rate="+4%")
    await comm.save(str(mp3_path))


async def build_video(slides: List[dict], out_mp4: Path, prefix: str) -> None:
    slide_dir = TMP_DIR / prefix
    slide_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    await asyncio.gather(
        *[synth_audio(s["narration"], slide_dir / f"slide_{i:02d}.mp3") for i, s in enumerate(slides)]
    )

    segment_paths: List[Path] = []
    for i, s in enumerate(slides):
        png = slide_dir / f"slide_{i:02d}.png"
        mp3 = slide_dir / f"slide_{i:02d}.mp3"
        seg = slide_dir / f"seg_{i:02d}.mp4"
        render_slide(
            png,
            tag=s["tag"],
            title=s["title"],
            bullets=s["bullets"],
            chart_file=s.get("chart"),
            kpi_badges=s.get("kpis"),
        )
        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-loop",
                "1",
                "-framerate",
                "2",
                "-i",
                str(png),
                "-i",
                str(mp3),
                "-c:v",
                "libx264",
                "-tune",
                "stillimage",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-ar",
                "44100",
                "-shortest",
                str(seg),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        segment_paths.append(seg)

    concat_list = slide_dir / "concat.txt"
    concat_list.write_text("\n".join(f"file '{p.as_posix()}'" for p in segment_paths), encoding="utf-8")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(out_mp4)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def project_explanation_slides() -> List[dict]:
    return [
        {
            "tag": "Project Walkthrough",
            "title": "Engagement, Satisfaction & Burnout Diagnostics — Palo Alto Networks",
            "bullets": [
                "Shifts HR analytics from reactive attrition prediction to preventive employee well-being diagnostics.",
                "Combines 4 ordinal scales into a unified Engagement Index and Satisfaction Stability Score.",
                "Stratifies 1,470 employees into Low, Medium, and High Burnout Risk tiers using OverTime & Work-Life Balance.",
                "Delivers a 5-module Streamlit dashboard, Research Paper, Government Executive Summary, and unit tests.",
            ],
            "kpis": [
                ("Engagement Index", "57.4 / 100"),
                ("High Burnout", "126 (8.6%)"),
                ("WLB Index", "2.76 / 4.0"),
                ("Stability Score", "45.2%"),
                ("Burnout Risk", "3.65x Attr."),
            ],
            "narration": (
                "Hello and welcome to the walkthrough of our Employee Engagement, Satisfaction, and Burnout Diagnostic Analysis "
                "project for Palo Alto Networks. Instead of waiting until employees resign, this framework detects declining "
                "engagement and burnout signals early across 1,470 employee records."
            ),
        },
        {
            "tag": "Engagement Health",
            "title": "Unified Engagement Index: Stayed vs. Left",
            "bullets": [
                "Employees who stayed averaged 58.79 on the Engagement Index vs. 50.42 for departed staff (-8.37 pts).",
                "Departed employees worked OverTime at more than double the rate of stayed staff (53.6% vs. 23.4%).",
                "Job Satisfaction, Environment Satisfaction, and Job Involvement all show clear drops prior to departure.",
            ],
            "chart": "fig1_engagement_overview.png",
            "narration": (
                "First, we validated all 1-to-4 ordinal scales and built a standardized 0-to-100 Engagement Index. "
                "Comparing stayed versus departed employees reveals an 8.37-point engagement gap and more than double the overtime rate "
                "among those who left."
            ),
        },
        {
            "tag": "Burnout & Workload",
            "title": "High Burnout Risk Drives 3.65x Higher Attrition",
            "bullets": [
                "High Burnout Risk (OverTime = Yes & WLB <= 2, n = 126) experiences a 33.33% attrition rate vs. 9.13% for Low Risk.",
                "Crucially, High Burnout staff score higher on Engagement (60.12) — burnout hits committed performers first.",
                "Frequent business travel (24.91% vs. 8.00% attrition) and long commutes (20.67%) compound workload strain.",
            ],
            "chart": "fig2_burnout_risk_tiers.png",
            "narration": (
                "Our burnout stratification uncovered a critical insight: the 126 employees in High Burnout Risk leave at 33.33 percent, "
                "which is 3.65 times higher than Low-Risk peers. Even more striking, their engagement score is slightly higher, meaning "
                "burnout strikes dedicated performers from overload before disengagement sets in."
            ),
        },
        {
            "tag": "Manager Action Panel",
            "title": "Early-Warning Alerts & Preventive Interventions",
            "bullets": [
                "Flags active employees with High Burnout Risk or Engagement Index below threshold for immediate manager action.",
                "Maps each flagged employee to tailored interventions: Overtime Caps, Role Audits, Travel Rotation, or Growth Plans.",
                "Interactive Streamlit filters support Department, Job Role, Overtime, Engagement cutoff, and Tenure ranges.",
            ],
            "chart": "fig6_manager_alerts.png",
            "narration": (
                "Finally, our Manager Action Panel surfaces active employees needing preventive workload relief or re-engagement, "
                "allowing HR leaders to filter by department, role, overtime, and tenure and download prioritized intervention lists. Thank you!"
            ),
        },
    ]


def internship_experience_slides() -> List[dict]:
    return [
        {
            "tag": "Internship Reflection",
            "title": "Internship Experience, Learnings & Feedback",
            "bullets": [
                "Built an end-to-end preventive HR diagnostic suite for Palo Alto Networks during the Unified Mentor program.",
                "Combined statistical validation, burnout stratification, interactive Streamlit UI, PDFs, and automated unit tests.",
            ],
            "narration": (
                "Hi everyone. In this short reflection, I want to share my experience and key learnings from building the "
                "Employee Engagement, Satisfaction, and Burnout Diagnostic Analysis project for Palo Alto Networks."
            ),
        },
        {
            "tag": "Technical Takeaways",
            "title": "What the Burnout Data Taught Me",
            "bullets": [
                "Lesson 1 — Validate ordinal scales and construct composite indices before modeling.",
                "Lesson 2 — Never assume burnout equals low involvement: High Burnout staff were highly engaged (60.12) yet left at 33.33%.",
                "Lesson 3 — Modular Python packages and unit tests keep dashboards, charts, and PDFs 100% consistent.",
            ],
            "chart": "fig3_workload_stressors.png",
            "narration": (
                "Working on this dataset taught me that burnout does not always look like apathy—high-burnout employees were actually "
                "more involved, yet overwhelmed by overtime and poor work-life balance. Structuring the codebase into modular Python "
                "packages with automated unit tests kept every visual and report consistent."
            ),
        },
        {
            "tag": "Stakeholder Impact",
            "title": "Preventive Analytics for HR & Public-Sector Leaders",
            "bullets": [
                "Translated technical burnout metrics into a 90-day preventive roadmap for government & cyber workforce stakeholders.",
                "Future dataset enhancement: adding quarterly pulse-survey timestamps would enable early-warning trend forecasting.",
            ],
            "chart": "fig5_role_burnout_heatmap.png",
            "narration": (
                "Translating these diagnostics into both a research paper and an executive summary for government stakeholders showed how "
                "preventive well-being metrics can protect scarce cybersecurity talent. Thank you for watching!"
            ),
        },
    ]


def main() -> None:
    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR)
    asyncio.run(
        build_video(project_explanation_slides(), REPORTS_DIR / "Project_Explanation_Video.mp4", "project_explainer")
    )
    asyncio.run(
        build_video(internship_experience_slides(), REPORTS_DIR / "Internship_Experience_Video.mp4", "internship_exp")
    )
    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR)
    print("Generated both narrated MP4 videos in reports/")


if __name__ == "__main__":
    main()
