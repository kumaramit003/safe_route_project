"""
Generate SafeRoute final plots (4D) + slide decks (PDF + PPTX).

Dimensions:
  1) Crime (NIBRS arrestee age proxy)
  2) Infrastructure (Seattle light poles + streetlight coverage)
  3) Crash (FARS national pedestrian trend + sensitivity proxy)
  4) Environment (Road weather air temperature; cold exposure proxy)

Outputs:
  - /final_structured_plots_4d/*.png
  - SafeRoute_Environmental_Analysis_Slides_4D.pdf

"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch

from pptx import Presentation
from pptx.util import Inches

# ----------------------------
# INPUT FILES (update if needed)
# ----------------------------
NIBRS_ARRESTEE_PATH = "/Downloads/WA-2024/NIBRS_ARRESTEE.csv"
LIGHT_POLES_PATH    = "/Downloads/Seattle_City_Light_Poles_-4573973478323623809.csv"
FARS_SUMMARY_PATH   = "/Downloads/FileName.txt"
WEATHER_PATH        = "/Downloads//Road_Weather_Information_Stations_20260303.csv"

# ----------------------------
# OUTPUTS
# ----------------------------
OUT_DIR = "/Downloads/final_structured_plots_4d"
os.makedirs(OUT_DIR, exist_ok=True)

PDF_SLIDES_PATH  = "/Downloads/SafeRoute_Environmental_Analysis_Slides_4D.pdf"


def savefig(name: str) -> str:
    path = os.path.join(OUT_DIR, name)
    plt.savefig(path, dpi=300, bbox_inches="tight")
    return path


def main():
    # SECTION 1 — CRIME
    arrestee = pd.read_csv(NIBRS_ARRESTEE_PATH)

    age_col = next((c for c in arrestee.columns if "AGE" in c.upper()), None)
    if age_col is None:
        raise ValueError("No AGE-like column found in NIBRS_ARRESTEE.csv")

    arrestee[age_col] = pd.to_numeric(arrestee[age_col], errors="coerce")
    arrestee_clean = arrestee[(arrestee[age_col] >= 0) & (arrestee[age_col] <= 100)].copy()

    # A. Full age distribution
    plt.figure()
    plt.hist(arrestee_clean[age_col].dropna(), bins=30)
    plt.title("Crime Records by Age (Full Dataset Distribution)")
    plt.xlabel("Age")
    plt.ylabel("Number of Records")
    p_crime_full = savefig("crime_A_full_distribution.png")
    plt.show()

    # B. Age buckets (10-year intervals)
    bins = list(range(0, 101, 10))
    arrestee_clean["AgeBucket"] = pd.cut(arrestee_clean[age_col], bins=bins, right=False)
    bucket_counts = arrestee_clean["AgeBucket"].value_counts().sort_index()

    plt.figure()
    plt.bar(bucket_counts.index.astype(str), bucket_counts.values)
    plt.xticks(rotation=90)
    plt.title("Crime Records by Age Buckets (10-Year Intervals)")
    plt.ylabel("Number of Records")
    plt.xlabel("Age Bucket")
    p_crime_buckets = savefig("crime_B_age_buckets.png")
    plt.show()

    # C. Children vs seniors group comparison
    children_crime = arrestee_clean[arrestee_clean[age_col] < 18].shape[0]
    seniors_crime  = arrestee_clean[arrestee_clean[age_col] >= 65].shape[0]

    plt.figure()
    plt.bar(["Children (<18)", "Seniors (65+)"], [children_crime, seniors_crime])
    plt.title("Crime Records: Children vs Seniors")
    plt.ylabel("Number of Records")
    plt.xlabel("Age Group")
    p_crime_groups = savefig("crime_C_children_vs_seniors.png")
    plt.show()

    # Crime index (normalized within these 2 groups)
    den = children_crime + seniors_crime
    crime_idx_children = children_crime / den if den else np.nan
    crime_idx_seniors  = seniors_crime / den if den else np.nan

    # SECTION 2 — INFRASTRUCTURE (Lighting)
    light_poles = pd.read_csv(LIGHT_POLES_PATH)
    if "Has Streetlight" not in light_poles.columns:
        raise ValueError("Expected column 'Has Streetlight' missing in lighting dataset.")

    coverage_counts = light_poles["Has Streetlight"].value_counts()

    # A. Infrastructure reality
    plt.figure()
    plt.bar(coverage_counts.index.astype(str), coverage_counts.values)
    plt.title("Streetlight Coverage (Full Infrastructure Reality)")
    plt.ylabel("Number of Poles")
    plt.xlabel("Has Streetlight")
    p_light_reality = savefig("lighting_A_full_reality.png")
    plt.show()

    total_poles = len(light_poles)
    lit_poles = coverage_counts.get("Yes", 0)
    coverage_ratio = lit_poles / total_poles if total_poles else np.nan
    infra_risk_base = 1 - coverage_ratio

    # B. Vulnerability interpretation
    children_multiplier_infra = 1.0
    seniors_multiplier_infra  = 1.3

    children_infra = infra_risk_base * children_multiplier_infra
    seniors_infra  = infra_risk_base * seniors_multiplier_infra

    plt.figure()
    plt.bar(["Children (<18)", "Seniors (65+)"], [children_infra, seniors_infra])
    plt.title("Infrastructure Vulnerability by Age Group (Lighting Proxy)")
    plt.ylabel("Relative Infrastructure Risk")
    plt.xlabel("Age Group")
    p_light_effect = savefig("lighting_B_age_effect.png")
    plt.show()

    
    # SECTION 3 — CRASH
    
    fars = pd.read_csv(FARS_SUMMARY_PATH, sep="\t")
    if "colname" not in fars.columns:
        raise ValueError("Expected 'colname' column missing in FileName.txt")

    ped = fars[fars["colname"] == "Pedestrians"]
    if ped.empty:
        raise ValueError("Row 'Pedestrians' not found in FileName.txt")

    years = [str(y) for y in range(1994, 2024)]
    vals = []
    for y in years:
        if y in ped.columns:
            v = ped[y].values[0]
            vals.append(np.nan if v == "-" else float(v))
        else:
            vals.append(np.nan)

    # A. Crash trend
    plt.figure()
    plt.plot(years, vals)
    plt.xticks(rotation=90)
    plt.title("National Pedestrian Fatalities Trend (Full Data Context)")
    plt.ylabel("Fatalities")
    plt.xlabel("Year")
    p_crash_trend = savefig("crash_A_full_trend.png")
    plt.show()

    # B. Crash sensitivity proxy
    crash_children = 1.0
    crash_seniors  = 1.4

    plt.figure()
    plt.bar(["Children (<18)", "Seniors (65+)"], [crash_children, crash_seniors])
    plt.title("Crash Vulnerability Sensitivity by Age Group")
    plt.ylabel("Relative Crash Sensitivity")
    plt.xlabel("Age Group")
    p_crash_effect = savefig("crash_B_age_effect.png")
    plt.show()

    # SECTION 4 — ENVIRONMENT (Temperature)
    
    weather = pd.read_csv(WEATHER_PATH)
    weather["AirTemperature"] = pd.to_numeric(weather["AirTemperature"], errors="coerce")

    # A. Temperature distribution
    plt.figure()
    plt.hist(weather["AirTemperature"].dropna(), bins=30)
    plt.title("Air Temperature Distribution (Road Weather Stations)")
    plt.xlabel("Air Temperature (°F)")
    plt.ylabel("Frequency")
    p_env_reality = savefig("env_A_air_temp_distribution.png")
    plt.show()

    # B. Cold exposure proxy
    cold_threshold = 45  # proxy; document as assumption
    cold_events = weather[weather["AirTemperature"] < cold_threshold].shape[0]
    total_events = weather.shape[0]
    cold_ratio = cold_events / total_events if total_events else np.nan

    children_multiplier_env = 1.1
    seniors_multiplier_env  = 1.4

    children_env = cold_ratio * children_multiplier_env
    seniors_env  = cold_ratio * seniors_multiplier_env

    plt.figure()
    plt.bar(["Children (<18)", "Seniors (65+)"], [children_env, seniors_env])
    plt.title("Environmental Sensitivity Index (Cold Exposure Proxy)")
    plt.ylabel("Relative Environmental Risk")
    plt.xlabel("Age Group")
    p_env_effect = savefig("env_B_age_effect.png")
    plt.show()

    # SECTION 5 — Combined Radar (4D)
    factors = ["Crime (Index)", "Crash (Sensitivity)", "Infrastructure (Index)", "Environment (Cold Proxy)"]
    children_vals = [crime_idx_children, crash_children, children_infra, children_env]
    seniors_vals  = [crime_idx_seniors,  crash_seniors,  seniors_infra,  seniors_env]

    angles = np.linspace(0, 2*np.pi, len(factors), endpoint=False).tolist()
    angles += angles[:1]

    children_plot = children_vals + children_vals[:1]
    seniors_plot  = seniors_vals + seniors_vals[:1]

    plt.figure()
    ax = plt.subplot(111, polar=True)
    ax.plot(angles, children_plot, label="Children")
    ax.plot(angles, seniors_plot,  label="Seniors")
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(factors)
    plt.title("Environmental Risk Profile Comparison (4 Dimensions)")
    plt.legend(loc="upper right", bbox_to_anchor=(1.35, 1.1))
    p_radar_4d = savefig("radar_C_4d_profile.png")
    plt.show()

    # Build Slides PDF
    slides = [
        ("Section A — Environmental Reality", None),
        ("Crime — Full Age Distribution", p_crime_full),
        ("Crime — Age Buckets (10-Year Intervals)", p_crime_buckets),
        ("Infrastructure — Streetlight Coverage", p_light_reality),
        ("Crash — Pedestrian Fatalities Trend", p_crash_trend),
        ("Environment — Air Temperature Distribution", p_env_reality),
        ("Section B — Group-Specific Risk Interpretation", None),
        ("Crime — Children vs Seniors", p_crime_groups),
        ("Infrastructure — Vulnerability by Age Group", p_light_effect),
        ("Crash — Vulnerability Sensitivity by Age", p_crash_effect),
        ("Environment — Cold Exposure Sensitivity (Proxy)", p_env_effect),
        ("Section C — Combined Risk Profile", None),
        ("Radar Comparison — Risk Signature (4 Dimensions)", p_radar_4d),
    ]

    styles = getSampleStyleSheet()
    title_style = styles["Heading1"]

    doc = SimpleDocTemplate(
        PDF_SLIDES_PATH,
        pagesize=landscape(letter),
        leftMargin=0.7*inch, rightMargin=0.7*inch,
        topMargin=0.5*inch, bottomMargin=0.5*inch
    )

    elements = []
    for i, (title, img_path) in enumerate(slides):
        elements.append(Paragraph(title, title_style))
        elements.append(Spacer(1, 0.25*inch))
        if img_path:
            elements.append(Image(img_path, width=10.5*inch, height=5.5*inch))
        else:
            elements.append(Spacer(1, 4.5*inch))
        if i < len(slides) - 1:
            elements.append(PageBreak())

    doc.build(elements)


    print("Saved plots to:", OUT_DIR)
    print("Saved slides PDF:", PDF_SLIDES_PATH)


if __name__ == "__main__":
    main()