import base64
from datetime import datetime
import io
import json
import math
import os
from typing import Any, Dict, List, Optional, Tuple
from urllib import error as urlerror
from urllib import request as urlrequest

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="iLearn-Uganda | Primary Maths", layout="wide")

TABS = ["Take Quiz", "NCDC Syllabus", "Lesson Plan", "Dashboard"]

SPREADSHEET_ID = "12Kv-84apVPF5BRDF84wiWJ5l3j8X9rAYHpu3A9KAhWo"
QUIZ_LOG_SHEET_NAME = "Quiz_Marks_Log"
QUIZ_LOG_HEADERS = [
    "Timestamp",
    "Pupil Name",
    "School",
    "District",
    "Class",
    "Question ID",
    "Question",
    "Selected Answer",
    "Correct",
    "Marks Earned",
    "Max Marks",
]

LOGO_FILENAMES = ["ilearn_uganda_logo.png", "image_b5d6e7.png", "logo.png"]

FALLBACK_LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">'
    "<defs>"
    '<linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0%" stop-color="#13a65b"/>'
    '<stop offset="100%" stop-color="#064e2c"/>'
    "</linearGradient>"
    "</defs>"
    '<rect x="8" y="8" width="112" height="112" rx="26" fill="url(#g)"/>'
    '<path d="M28 84 Q46 76 64 84 Q82 76 100 84 L100 42 Q82 36 64 44 Q46 36 28 42 Z" fill="none" stroke="#ffffff" stroke-width="4" stroke-linejoin="round"/>'
    '<line x1="64" y1="44" x2="64" y2="84" stroke="#ffffff" stroke-width="3.5"/>'
    '<circle cx="64" cy="48" r="14" fill="#0d7c47" stroke="#ffffff" stroke-width="3.5"/>'
    '<path d="M64 56 L64 45 M64 49 Q57 44 58 39 Q63 40 64 46 M64 49 Q71 44 70 39 Q65 40 64 46" fill="none" stroke="#FCDC04" stroke-width="2.5" stroke-linecap="round"/>'
    "</svg>"
)

TAB_MARGIN_STYLES: Dict[str, Dict[str, str]] = {
    "Take Quiz": {
        "accent": "#0B6E3F",
        "border_tint": "#15803D",
        "pill_bg": "#DCFCE7",
        "pill_text": "#052E16",
        "note": "Practice & Assessment Margin",
    },
    "NCDC Syllabus": {
        "accent": "#0369A1",
        "border_tint": "#0284C7",
        "pill_bg": "#E0F2FE",
        "pill_text": "#0C4A6E",
        "note": "Curriculum Guide Margin",
    },
    "Lesson Plan": {
        "accent": "#1D4ED8",
        "border_tint": "#2563EB",
        "pill_bg": "#DBEAFE",
        "pill_text": "#1E3A8A",
        "note": "Mathematics Lesson Plan Sheet",
    },
    "Dashboard": {
        "accent": "#B45309",
        "border_tint": "#D97706",
        "pill_bg": "#FEF3C7",
        "pill_text": "#78350F",
        "note": "Standings, Lesson Plan & Analytics Margin",
    },
}


def apply_high_contrast_theme(active_tab: str) -> None:
    """Applies high-contrast styling for the active tab without f-string brace errors."""
    margin_theme = TAB_MARGIN_STYLES.get(active_tab, TAB_MARGIN_STYLES["Take Quiz"])
    accent = margin_theme["accent"]
    border_tint = margin_theme["border_tint"]
    pill_bg = margin_theme["pill_bg"]
    pill_text = margin_theme["pill_text"]

    st.markdown(
        f"""
        <style>
        .stApp {{
            background: linear-gradient(180deg, #D5E6DC 0%, #C6DDD0 55%, #B8D4C4 100%);
            color: #0F172A;
        }}

        .stApp p, .stApp li, .stApp label, .stApp span,
        .stMarkdown, [data-testid="stWidgetLabel"] p,
        [data-testid="stCaptionContainer"] {{
            color: #0F172A !important;
        }}

        .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{
            color: #064E2C !important;
            font-weight: 800 !important;
        }}

        div[data-baseweb="input"] > div,
        div[data-baseweb="select"] > div,
        div[data-baseweb="textarea"] > div {{
            background-color: #FFFFFF !important;
            border: 1.5px solid #475569 !important;
            border-radius: 8px !important;
            color: #0F172A !important;
        }}

        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea {{
            color: #0F172A !important;
            font-weight: 500 !important;
        }}

        div[role="radiogroup"] label {{
            background: #F8FAFC;
            border: 1.5px solid #94A3B8;
            border-radius: 8px;
            padding: 0.45rem 0.75rem;
            margin-bottom: 0.35rem;
            font-weight: 600;
        }}

        div[role="radiogroup"] label:hover {{
            border-color: {accent};
            background: #F0FDF4;
        }}

        .stButton > button {{
            border: 1.5px solid #064E2C !important;
            font-weight: 700 !important;
            border-radius: 8px !important;
        }}

        .stButton > button[kind="secondary"] {{
            background-color: #FFFFFF !important;
            color: #064E2C !important;
        }}

        .stButton > button[kind="secondary"]:hover {{
            background-color: #DCFCE7 !important;
            border-color: #052E16 !important;
        }}

        .stButton > button[kind="primary"] {{
            background-color: #0B6E3F !important;
            color: #FFFFFF !important;
            border-color: #052E16 !important;
        }}

        .stButton > button[kind="primary"] p {{
            color: #FFFFFF !important;
        }}

        .ug-margin-rail {{
            border-left: 7px solid {accent};
            border-top: 1.5px solid #94A3B8;
            border-right: 1.5px solid #94A3B8;
            border-bottom: 1.5px solid #94A3B8;
            background: #FFFFFF;
            border-radius: 12px;
            padding: 0.8rem 0.85rem;
            margin-left: -1.5rem;
            width: calc(100% + 1.5rem);
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.12);
        }}

        .ug-margin-badge {{
            display: inline-block;
            background: {pill_bg};
            color: {pill_text} !important;
            border: 1px solid {accent};
            font-size: 0.78rem;
            font-weight: 800;
            padding: 0.22rem 0.6rem;
            border-radius: 999px;
            margin-top: 0.35rem;
        }}

        .top-left-tab-label {{
            font-size: 0.82rem;
            font-weight: 800;
            color: #052E16;
            margin-bottom: 0.25rem;
        }}

        .ug-title-banner {{
            display: flex;
            align-items: center;
            gap: 0.9rem;
            padding: 0.9rem 1.2rem;
            background: #FFFFFF;
            border: 1.5px solid #94A3B8;
            border-left: 7px solid {accent};
            border-radius: 14px;
            box-shadow: 0 5px 16px rgba(15, 23, 42, 0.12);
        }}

        .ug-flag-stripes {{
            display: inline-flex;
            flex-direction: column;
            width: 16px;
            height: 48px;
            border-radius: 3px;
            overflow: hidden;
            border: 1.5px solid #1E293B;
            flex-shrink: 0;
        }}

        .ug-stripe-black {{ flex: 1; background-color: #000000; }}
        .ug-stripe-yellow {{ flex: 1; background-color: #FCDC04; }}
        .ug-stripe-red {{ flex: 1; background-color: #D90000; }}

        .ug-main-heading {{
            font-size: 2rem;
            font-weight: 800;
            line-height: 1.2;
            margin: 0;
        }}

        .ug-subtitle {{
            font-size: 0.9rem;
            font-weight: 600;
            color: #1E293B !important;
            margin-top: 0.2rem;
        }}

        .ug-brand-black {{ color: #000000 !important; }}
        .ug-brand-yellow {{ color: #B45309 !important; }}
        .ug-brand-red {{ color: #DC2626 !important; }}

        .badge-card {{
            border: 1.5px solid #94A3B8;
            border-radius: 12px;
            padding: 0.85rem 1rem;
            background: #FFFFFF;
            margin-bottom: 0.5rem;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.10);
        }}

        .ug-workspace-card {{
            background: #FFFFFF;
            border: 1.5px solid {border_tint};
            border-left: 7px solid {accent};
            border-radius: 16px;
            padding: 1.4rem 1.6rem;
            box-shadow: 0 6px 20px rgba(15, 23, 42, 0.12);
        }}

        .lp-clean-sheet {{
            background: #FFFFFF;
            color: #0F172A;
            border: 1.5px solid #334155;
            border-radius: 8px;
            padding: 1.2rem 1.4rem;
            font-size: 0.94rem;
        }}

        .lp-clean-sheet table {{
            width: 100%;
            border-collapse: collapse;
            margin: 0.5rem 0 0.9rem 0;
        }}

        .lp-clean-sheet th, .lp-clean-sheet td {{
            border: 1.5px solid #1E293B;
            padding: 0.45rem 0.6rem;
            text-align: left;
            vertical-align: top;
        }}

        .lp-clean-sheet th {{
            background: #E2E8F0;
            font-weight: 800;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 1. LOGO & IN-MEMORY DIAGRAM RENDERER
# ==============================================================================


def get_logo_source() -> Tuple[str, Any]:
    """Returns ('file', path) if a local logo file exists, else ('svg_uri', data_uri)."""
    for fname in LOGO_FILENAMES:
        if os.path.exists(fname):
            return ("file", fname)
    encoded = base64.b64encode(FALLBACK_LOGO_SVG.encode("utf-8")).decode("utf-8")
    return ("svg_uri", f"data:image/svg+xml;base64,{encoded}")


def _draw_angle_arc(
    ax: Any,
    vertex: Tuple[float, float],
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    radius: float = 0.55,
    color: str = "#1d4ed8",
) -> None:
    """Draws a clean angle arc at `vertex` between rays toward `p1` and `p2`."""
    ang1 = math.degrees(math.atan2(p1[1] - vertex[1], p1[0] - vertex[0]))
    ang2 = math.degrees(math.atan2(p2[1] - vertex[1], p2[0] - vertex[0]))
    diff = (ang2 - ang1) % 360.0
    if diff > 180.0:
        ang1, ang2 = ang2, ang1
        diff = 360.0 - diff
    theta = np.linspace(math.radians(ang1), math.radians(ang1 + diff), 40)
    xs = vertex[0] + radius * np.cos(theta)
    ys = vertex[1] + radius * np.sin(theta)
    ax.plot(xs, ys, color=color, linewidth=2.2)


def _draw_double_tick(
    ax: Any,
    a: Tuple[float, float],
    b: Tuple[float, float],
    frac: float = 0.48,
    tick_len: float = 0.28,
    sep: float = 0.14,
) -> None:
    """Draws double equality tick marks (`||`) perpendicular to segment AB."""
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    length = math.hypot(dx, dy)
    if length == 0:
        return
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    mx = a[0] + frac * dx
    my = a[1] + frac * dy
    for offset in (-sep / 2.0, sep / 2.0):
        cx = mx + offset * ux
        cy = my + offset * uy
        ax.plot(
            [cx - (tick_len / 2.0) * nx, cx + (tick_len / 2.0) * nx],
            [cy - (tick_len / 2.0) * ny, cy + (tick_len / 2.0) * ny],
            color="#1d4ed8",
            linewidth=2.2,
        )


@st.cache_data(show_spinner=False)
def get_diagram_png(diagram_type: Optional[str]) -> Optional[bytes]:
    """Generates clean mathematical diagrams in memory as PNG bytes."""
    if not diagram_type:
        return None

    buf = io.BytesIO()

    if diagram_type == "venn":
        fig, ax = plt.subplots(figsize=(5.8, 4.4))
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 7.6)
        ax.set_aspect("equal")
        ax.axis("off")

        univ = patches.Rectangle((0.6, 0.5), 8.8, 6.2, linewidth=2.5, edgecolor="#0F172A", facecolor="#FFFFFF")
        ax.add_patch(univ)
        ax.text(0.6, 6.9, "E", fontsize=14, fontweight="bold", color="#0F172A")

        circle_a = patches.Circle((3.9, 3.6), 2.1, linewidth=2.5, edgecolor="#0F172A", facecolor="none")
        circle_b = patches.Circle((6.1, 3.6), 2.1, linewidth=2.5, edgecolor="#0F172A", facecolor="none")
        ax.add_patch(circle_a)
        ax.add_patch(circle_b)

        ax.text(3.9, 5.95, "A", fontsize=13, fontweight="bold", ha="center", va="bottom", color="#0F172A")
        ax.text(6.1, 5.95, "B", fontsize=13, fontweight="bold", ha="center", va="bottom", color="#0F172A")

        ax.text(2.5, 4.0, "e", fontsize=13, fontweight="bold", color="#0F172A")
        ax.text(2.8, 2.5, "f", fontsize=13, fontweight="bold", color="#0F172A")
        ax.text(4.9, 4.1, "a", fontsize=13, fontweight="bold", color="#0F172A")
        ax.text(4.9, 2.8, "i", fontsize=13, fontweight="bold", color="#0F172A")
        ax.text(7.2, 4.0, "b", fontsize=13, fontweight="bold", color="#0F172A")
        ax.text(7.0, 2.5, "c", fontsize=13, fontweight="bold", color="#0F172A")
        ax.text(8.5, 1.0, "g", fontsize=13, fontweight="bold", color="#0F172A")

        fig.savefig(buf, format="png", dpi=220, bbox_inches="tight")
        plt.close(fig)
        return buf.getvalue()

    if diagram_type == "marks_table":
        fig, ax = plt.subplots(figsize=(7.2, 1.8))
        ax.axis("off")
        columns = ["Maths", "Eng", "SST", "SCI", "CAPE 1", "Kiswahili"]
        rows = [["70", "80", "70", "50", "90", "50"]]
        table = ax.table(cellText=rows, colLabels=columns, cellLoc="center", loc="center")
        table.auto_set_font_size(False)
        table.set_fontsize(11)
        table.scale(1.1, 1.8)
        fig.savefig(buf, format="png", dpi=220, bbox_inches="tight")
        plt.close(fig)
        return buf.getvalue()

    if diagram_type == "okello_land":
        fig, ax = plt.subplots(figsize=(6.2, 4.5))
        ax.set_xlim(-1.3, 11.6)
        ax.set_ylim(-1.2, 9.0)
        ax.set_aspect("equal")
        ax.axis("off")

        plot_r = patches.Rectangle((0, 0), 10, 5, linewidth=2.5, edgecolor="#0F172A", facecolor="#FFFFFF")
        ax.add_patch(plot_r)
        ax.text(5.0, 2.3, "R", fontsize=14, fontweight="bold", ha="center", color="#0F172A")
        ax.text(5.0, -0.75, "10 m", fontsize=12, fontweight="bold", ha="center", color="#0F172A")
        ax.text(10.35, 2.4, "5 m", fontsize=12, fontweight="bold", va="center", color="#0F172A")

        plot_p = patches.Rectangle((0, 5), 4, 3, linewidth=2.5, edgecolor="#0F172A", facecolor="#FFFFFF")
        ax.add_patch(plot_p)
        ax.text(2.0, 6.3, "P", fontsize=14, fontweight="bold", ha="center", color="#0F172A")
        ax.text(2.0, 5.25, "4 m", fontsize=11, fontweight="bold", ha="center", color="#0F172A")
        ax.text(-1.05, 6.4, "3 m", fontsize=12, fontweight="bold", va="center", color="#0F172A")

        plot_q = patches.Rectangle((4, 5), 6, 3, linewidth=2.5, edgecolor="#0F172A", facecolor="#FFFFFF")
        ax.add_patch(plot_q)
        ax.text(7.0, 6.3, "Q", fontsize=14, fontweight="bold", ha="center", color="#0F172A")

        fig.savefig(buf, format="png", dpi=220, bbox_inches="tight")
        plt.close(fig)
        return buf.getvalue()

    if diagram_type == "p7_q04_angles":
        fig, ax = plt.subplots(figsize=(6.8, 3.6))
        ax.set_xlim(-0.8, 11.2)
        ax.set_ylim(-0.7, 4.7)
        ax.set_aspect("equal")
        ax.axis("off")

        y_top = 3.8
        y_bot = 0.2

        ax.plot([0.2, 10.6], [y_top, y_top], color="#0F172A", linewidth=2.5)
        ax.plot([-0.4, 10.4], [y_bot, y_bot], color="#0F172A", linewidth=2.5)

        A = (3.4, y_top)
        B = (0.7, y_bot)
        C = (5.4, y_bot)
        ax.plot([B[0], A[0]], [B[1], A[1]], color="#0F172A", linewidth=2.5)
        ax.plot([A[0], C[0]], [A[1], C[1]], color="#0F172A", linewidth=2.5)

        t_d = 0.65
        D = (A[0] + t_d * (C[0] - A[0]), A[1] + t_d * (C[1] - A[1]))
        E = (9.1, y_top)
        ax.plot([D[0], E[0]], [D[1], E[1]], color="#0F172A", linewidth=2.5)

        _draw_double_tick(ax, B, A, frac=0.50)
        _draw_double_tick(ax, A, C, frac=0.36)

        _draw_angle_arc(ax, A, B, C, radius=0.45, color="#1d4ed8")
        _draw_angle_arc(ax, D, C, E, radius=0.48, color="#1d4ed8")
        _draw_angle_arc(ax, E, A, D, radius=0.65, color="#1d4ed8")

        ax.text
