"""CampusIQ - Polished Streamlit Frontend (5 Pages).

Connects strictly to the local FastAPI backend (http://127.0.0.1:8000).
Design language: Minimal Apple-inspired light UI with white/slate surfaces,
deep navy typography, crisp blue accents, subtle borders, and rounded cards.
"""

from __future__ import annotations

import io
import json
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

from app.config import BACKEND_URL, EVALUATION_DIR, MODEL_METADATA, OLLAMA_MODEL

# ------------------------------------------------------------------
# Page Config & Custom CSS
# ------------------------------------------------------------------
st.set_page_config(
    page_title="CampusIQ — Private On-Device University AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* ==============================================================
       CampusIQ — Consistent High-Contrast Light Theme (WCAG AA ≥ 4.5:1)
       ============================================================== */
    :root {
        color-scheme: light !important;
        --ciq-bg: #F8FAFC;
        --ciq-surface: #FFFFFF;
        --ciq-surface-alt: #F1F5F9;
        --ciq-text: #172033;
        --ciq-nav-text: #263449;
        --ciq-status-text: #334155;
        --ciq-secondary-text: #475569;
        --ciq-privacy-bg: #F0FDF4;
        --ciq-privacy-border: #86EFAC;
        --ciq-privacy-text: #166534;
        --ciq-border: #CBD5E1;
        --ciq-border-soft: #E2E8F0;
        --ciq-primary: #2563EB;
        --ciq-primary-hover: #1D4ED8;
        --ciq-primary-active: #1E40AF;
        --ciq-active-bg: #EFF6FF;
        --ciq-active-border: #BFDBFE;
        --ciq-active-text: #1E40AF;
        --ciq-btn-sec-bg: #F1F5F9;
        --ciq-btn-sec-hover: #E2E8F0;
        --ciq-btn-sec-active: #CBD5E1;
    }

    html,
    body,
    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"],
    [data-testid="stBottom"],
    [data-testid="stBottomBlockContainer"] {
        background-color: var(--ciq-bg) !important;
        color: var(--ciq-text) !important;
        font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
    }

    /* Hide default Streamlit footer/menu clutter; keep top header light & transparent */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    header[data-testid="stHeader"] {
        background-color: transparent !important;
    }
    [data-testid="stHeader"] button,
    [data-testid="stSidebarCollapseButton"] button,
    [data-testid="stExpandSidebarButton"] button {
        background-color: transparent !important;
        color: var(--ciq-nav-text) !important;
    }

    /* --------------------------------------------------------------
       Global Readable Text & Code Blocks (never black-on-black!)
       -------------------------------------------------------------- */
    [data-testid="stMain"] p,
    [data-testid="stMain"] li,
    [data-testid="stMain"] span,
    [data-testid="stMain"] label,
    [data-testid="stMain"] h1,
    [data-testid="stMain"] h2,
    [data-testid="stMain"] h3,
    [data-testid="stMain"] h4,
    [data-testid="stMain"] h5,
    [data-testid="stMain"] h6,
    [data-testid="stMain"] strong,
    [data-testid="stMain"] em,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li {
        color: var(--ciq-text);
    }

    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p,
    [data-testid="stCaptionContainer"] span,
    .stCaption {
        color: var(--ciq-secondary-text) !important;
        opacity: 1 !important;
    }

    /* Inline code & fenced code blocks — ALWAYS light surface + dark text */
    code,
    kbd,
    samp,
    pre,
    [data-testid="stCodeBlock"],
    [data-testid="stCodeBlock"] pre,
    [data-testid="stCodeBlock"] code,
    [data-testid="stMarkdownContainer"] code,
    [data-testid="stCaptionContainer"] code,
    section[data-testid="stSidebar"] code {
        background-color: var(--ciq-surface-alt) !important;
        color: var(--ciq-text) !important;
        border: 1px solid var(--ciq-border-soft) !important;
        border-radius: 5px !important;
        padding: 1px 6px !important;
        font-weight: 500 !important;
    }
    pre,
    [data-testid="stCodeBlock"] pre {
        padding: 12px 14px !important;
        overflow-x: auto;
    }

    /* --------------------------------------------------------------
       Sidebar — Darker, Clearer Hierarchy
       Nav labels: #263449 | Status: #334155 | Secondary: #475569
       -------------------------------------------------------------- */
    section[data-testid="stSidebar"],
    section[data-testid="stSidebar"] > div,
    [data-testid="stSidebarContent"],
    [data-testid="stSidebarUserContent"] {
        background-color: var(--ciq-surface) !important;
        color: var(--ciq-status-text) !important;
    }
    section[data-testid="stSidebar"] {
        border-right: 1px solid var(--ciq-border) !important;
    }
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] strong,
    section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] {
        color: var(--ciq-status-text) !important;
        opacity: 1 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] span {
        color: var(--ciq-secondary-text) !important;
        font-weight: 500 !important;
        opacity: 1 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] strong {
        color: var(--ciq-status-text) !important;
        font-weight: 700 !important;
    }
    section[data-testid="stSidebar"] hr {
        border-color: var(--ciq-border-soft) !important;
    }

    /* Sidebar radio navigation items */
    section[data-testid="stSidebar"] div[role="radiogroup"] {
        display: flex;
        flex-direction: column;
        gap: 6px;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label {
        background-color: transparent !important;
        border: 1px solid transparent !important;
        border-radius: 10px !important;
        padding: 9px 12px !important;
        margin: 0 !important;
        cursor: pointer;
        opacity: 1 !important;
        transition: background-color 0.15s ease, border-color 0.15s ease;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label p,
    section[data-testid="stSidebar"] div[role="radiogroup"] > label span,
    section[data-testid="stSidebar"] div[role="radiogroup"] > label div {
        color: var(--ciq-nav-text) !important;
        font-weight: 600 !important;
        font-size: 0.94rem !important;
        opacity: 1 !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
        background-color: var(--ciq-surface-alt) !important;
        border-color: var(--ciq-border) !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked),
    section[data-testid="stSidebar"] div[role="radiogroup"] > label[data-checked="true"],
    section[data-testid="stSidebar"] div[role="radiogroup"] > label[aria-checked="true"] {
        background-color: var(--ciq-active-bg) !important;
        border-color: var(--ciq-active-border) !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p,
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) span,
    section[data-testid="stSidebar"] div[role="radiogroup"] > label[data-checked="true"] p,
    section[data-testid="stSidebar"] div[role="radiogroup"] > label[aria-checked="true"] p {
        color: var(--ciq-active-text) !important;
        font-weight: 700 !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:focus-within {
        outline: 2px solid var(--ciq-primary) !important;
        outline-offset: 1px;
    }

    /* Main-page horizontal radio groups (e.g., Evaluation run selector) */
    [data-testid="stMain"] div[role="radiogroup"] > label p,
    [data-testid="stMain"] div[role="radiogroup"] > label span {
        color: var(--ciq-text) !important;
        font-weight: 500 !important;
        opacity: 1 !important;
    }

    /* --------------------------------------------------------------
       Brand, Hero, Cards, Metrics, Answer & Citation Containers
       -------------------------------------------------------------- */
    .ciq-brand {
        padding: 4px 0 14px 0;
        border-bottom: 1px solid var(--ciq-border-soft);
        margin-bottom: 14px;
    }
    .ciq-brand-title {
        font-size: 1.45rem;
        font-weight: 700;
        color: var(--ciq-text) !important;
        letter-spacing: -0.02em;
        margin: 0;
    }
    .ciq-brand-sub {
        font-size: 0.82rem;
        font-weight: 500;
        color: var(--ciq-secondary-text) !important;
        margin: 2px 0 0 0;
    }

    .ciq-hero {
        background: linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 100%) !important;
        border: 1px solid var(--ciq-active-border) !important;
        border-radius: 16px;
        padding: 22px 26px;
        margin-bottom: 18px;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    }
    .ciq-hero h1 {
        font-size: 1.6rem;
        font-weight: 700;
        color: var(--ciq-text) !important;
        margin: 0 0 6px 0;
        letter-spacing: -0.02em;
    }
    .ciq-hero p {
        font-size: 0.96rem;
        color: var(--ciq-status-text) !important;
        margin: 0;
        line-height: 1.5;
    }

    .ciq-card {
        background-color: var(--ciq-surface) !important;
        border: 1px solid var(--ciq-border) !important;
        border-radius: 14px;
        padding: 18px 20px;
        margin-bottom: 14px;
        box-shadow: 0 1px 6px rgba(15, 23, 42, 0.04);
        color: var(--ciq-text) !important;
    }
    .ciq-card h3 { color: var(--ciq-text) !important; }
    .ciq-card p, .ciq-card li { color: var(--ciq-status-text) !important; }

    .ciq-metric {
        background-color: var(--ciq-surface) !important;
        border: 1px solid var(--ciq-border) !important;
        border-radius: 14px;
        padding: 16px 18px;
        box-shadow: 0 1px 6px rgba(15, 23, 42, 0.04);
        height: 100%;
    }
    .ciq-metric-label {
        font-size: 0.78rem;
        font-weight: 600;
        color: var(--ciq-secondary-text) !important;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 6px;
    }
    .ciq-metric-value {
        font-size: 1.65rem;
        font-weight: 700;
        color: var(--ciq-text) !important;
        line-height: 1.15;
    }
    .ciq-metric-sub {
        font-size: 0.79rem;
        color: var(--ciq-secondary-text) !important;
        margin-top: 4px;
    }

    [data-testid="stMetric"] {
        background-color: var(--ciq-surface) !important;
        border: 1px solid var(--ciq-border) !important;
        border-radius: 12px !important;
        padding: 10px 14px !important;
    }
    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p,
    [data-testid="stMetricLabel"] div {
        color: var(--ciq-secondary-text) !important;
        font-weight: 600 !important;
    }
    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] div {
        color: var(--ciq-text) !important;
        font-weight: 700 !important;
    }

    /* Status Badges & Evidence Pills */
    .ciq-pill {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        margin-right: 6px;
        margin-bottom: 4px;
        border: 1px solid transparent;
    }
    .pill-blue  { background: #DBEAFE !important; color: #1E3A8A !important; border-color: #BFDBFE; }
    .pill-green { background: #DCFCE7 !important; color: #166534 !important; border-color: #86EFAC; }
    .pill-amber { background: #FEF3C7 !important; color: #78350F !important; border-color: #FDE68A; }
    .pill-red   { background: #FEE2E2 !important; color: #7F1D1D !important; border-color: #FECACA; }
    .pill-slate { background: var(--ciq-surface-alt) !important; color: var(--ciq-text) !important; border-color: var(--ciq-border); }

    /* Answer, User Prompt, Supporting Passage & Privacy Boxes */
    .ciq-answer-box {
        background-color: var(--ciq-surface) !important;
        border: 1px solid var(--ciq-border) !important;
        border-left: 4px solid var(--ciq-primary) !important;
        border-radius: 12px;
        padding: 16px 18px;
        margin-top: 6px;
        margin-bottom: 10px;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
        line-height: 1.6;
        color: var(--ciq-text) !important;
    }
    .ciq-answer-box p,
    .ciq-answer-box li,
    .ciq-answer-box strong {
        color: var(--ciq-text) !important;
    }

    .ciq-user-box {
        background-color: var(--ciq-active-bg) !important;
        border: 1px solid var(--ciq-active-border) !important;
        border-radius: 12px;
        padding: 12px 16px;
        margin-bottom: 8px;
        color: var(--ciq-text) !important;
        font-weight: 600;
    }

    .ciq-citation-card {
        background-color: var(--ciq-surface-alt) !important;
        border: 1px solid var(--ciq-border) !important;
        border-radius: 10px;
        padding: 11px 14px;
        margin-bottom: 8px;
        font-size: 0.87rem;
        line-height: 1.55;
        color: var(--ciq-text) !important;
    }

    .ciq-privacy-box {
        background-color: var(--ciq-privacy-bg) !important;
        border: 1px solid var(--ciq-privacy-border) !important;
        border-radius: 12px;
        padding: 12px 14px;
        font-size: 0.83rem;
        font-weight: 500;
        line-height: 1.5;
        color: var(--ciq-privacy-text) !important;
        margin-top: 12px;
    }
    .ciq-privacy-box strong {
        color: var(--ciq-privacy-text) !important;
        font-weight: 700 !important;
    }
    .ciq-privacy-box code {
        background-color: #DCFCE7 !important;
        color: var(--ciq-privacy-text) !important;
        border: 1px solid #86EFAC !important;
    }

    /* --------------------------------------------------------------
       Buttons: Light Secondary / Suggested Questions + Blue Primary
       -------------------------------------------------------------- */
    div.stButton > button,
    div.stFormSubmitButton > button,
    div.stDownloadButton > button,
    div[data-testid="stPopover"] > button,
    button[kind="secondary"],
    button[data-testid="stBaseButton-secondary"] {
        background-color: var(--ciq-btn-sec-bg) !important;
        color: var(--ciq-text) !important;
        border: 1px solid var(--ciq-border) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        opacity: 1 !important;
        transition: all 0.15s ease !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04) !important;
    }
    div.stButton > button p,
    div.stButton > button span,
    div.stFormSubmitButton > button p,
    div.stFormSubmitButton > button span,
    div.stDownloadButton > button p,
    div.stDownloadButton > button span,
    div[data-testid="stPopover"] > button p,
    div[data-testid="stPopover"] > button span,
    button[kind="secondary"] p,
    button[kind="secondary"] span,
    button[data-testid="stBaseButton-secondary"] p,
    button[data-testid="stBaseButton-secondary"] span {
        color: var(--ciq-text) !important;
        opacity: 1 !important;
    }
    div.stButton > button:hover,
    div.stFormSubmitButton > button:hover,
    div.stDownloadButton > button:hover,
    div[data-testid="stPopover"] > button:hover {
        background-color: var(--ciq-btn-sec-hover) !important;
        border-color: #94A3B8 !important;
        color: var(--ciq-text) !important;
    }
    div.stButton > button:active,
    div.stFormSubmitButton > button:active,
    div.stDownloadButton > button:active,
    div[data-testid="stPopover"] > button:active {
        background-color: var(--ciq-btn-sec-active) !important;
        border-color: #64748B !important;
    }
    div.stButton > button:focus-visible,
    div.stFormSubmitButton > button:focus-visible,
    div.stDownloadButton > button:focus-visible,
    div[data-testid="stPopover"] > button:focus-visible {
        outline: none !important;
        box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.30) !important;
    }

    /* Primary Buttons (Send, Process & Index, Run Benchmark) */
    div.stButton > button[kind="primary"],
    div.stButton > button[data-testid="stBaseButton-primary"],
    div.stFormSubmitButton > button[kind="primary"],
    div.stFormSubmitButton > button[kind="primaryFormSubmit"],
    div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"],
    div.stFormSubmitButton > button[data-testid="stBaseButton-primary"] {
        background-color: var(--ciq-primary) !important;
        border: 1px solid var(--ciq-primary-hover) !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 6px rgba(37, 99, 235, 0.25) !important;
    }
    div.stButton > button[kind="primary"] p,
    div.stButton > button[kind="primary"] span,
    div.stButton > button[data-testid="stBaseButton-primary"] p,
    div.stButton > button[data-testid="stBaseButton-primary"] span,
    div.stFormSubmitButton > button[kind="primary"] p,
    div.stFormSubmitButton > button[kind="primary"] span,
    div.stFormSubmitButton > button[kind="primaryFormSubmit"] p,
    div.stFormSubmitButton > button[kind="primaryFormSubmit"] span,
    div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] p,
    div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] span,
    div.stFormSubmitButton > button[data-testid="stBaseButton-primary"] p,
    div.stFormSubmitButton > button[data-testid="stBaseButton-primary"] span {
        color: #FFFFFF !important;
    }
    div.stButton > button[kind="primary"]:hover,
    div.stFormSubmitButton > button[kind="primaryFormSubmit"]:hover {
        background-color: var(--ciq-primary-hover) !important;
        border-color: var(--ciq-primary-active) !important;
    }
    div.stButton > button[kind="primary"]:active,
    div.stFormSubmitButton > button[kind="primaryFormSubmit"]:active {
        background-color: var(--ciq-primary-active) !important;
    }

    /* Disabled button state (readable muted slate) */
    div.stButton > button:disabled,
    div.stFormSubmitButton > button:disabled,
    div.stDownloadButton > button:disabled {
        background-color: var(--ciq-surface-alt) !important;
        border-color: var(--ciq-border) !important;
        color: var(--ciq-secondary-text) !important;
        opacity: 1 !important;
        cursor: not-allowed !important;
        box-shadow: none !important;
    }
    div.stButton > button:disabled p,
    div.stButton > button:disabled span,
    div.stFormSubmitButton > button:disabled p,
    div.stFormSubmitButton > button:disabled span {
        color: var(--ciq-secondary-text) !important;
    }

    /* --------------------------------------------------------------
       Inputs, Selectboxes, Dropdown Menus, Popovers & File Uploader
       -------------------------------------------------------------- */
    div[data-baseweb="input"],
    div[data-baseweb="base-input"],
    div[data-baseweb="select"] > div {
        background-color: var(--ciq-surface) !important;
        border: 1px solid var(--ciq-border) !important;
        border-radius: 10px !important;
        color: var(--ciq-text) !important;
    }
    div[data-baseweb="input"] input,
    div[data-baseweb="textarea"] textarea,
    div[data-testid="stNumberInput"] input {
        background-color: var(--ciq-surface) !important;
        color: var(--ciq-text) !important;
        -webkit-text-fill-color: var(--ciq-text) !important;
        caret-color: var(--ciq-primary) !important;
    }
    div[data-baseweb="input"] input::placeholder,
    div[data-baseweb="textarea"] textarea::placeholder {
        color: var(--ciq-secondary-text) !important;
        -webkit-text-fill-color: var(--ciq-secondary-text) !important;
        opacity: 1 !important;
    }
    div[data-baseweb="input"]:focus-within,
    div[data-baseweb="select"] > div:focus-within {
        border-color: var(--ciq-primary) !important;
        box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.20) !important;
    }
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] div,
    div[data-baseweb="select"] input,
    div[data-baseweb="select"] svg {
        color: var(--ciq-text) !important;
        fill: var(--ciq-status-text) !important;
    }

    div[data-baseweb="popover"],
    div[data-baseweb="popover"] > div,
    ul[role="listbox"],
    ul[role="listbox"] li,
    div[data-testid="stPopoverBody"],
    div[data-testid="stTooltipContent"] {
        background-color: var(--ciq-surface) !important;
        color: var(--ciq-text) !important;
        border-color: var(--ciq-border) !important;
    }
    ul[role="listbox"] li:hover,
    ul[role="listbox"] li[aria-selected="true"] {
        background-color: var(--ciq-active-bg) !important;
        color: var(--ciq-active-text) !important;
        font-weight: 600 !important;
    }

    [data-testid="stNumberInput"] button {
        background-color: var(--ciq-surface-alt) !important;
        color: var(--ciq-text) !important;
        border-color: var(--ciq-border) !important;
    }
    [data-testid="stNumberInput"] button:hover {
        background-color: var(--ciq-btn-sec-hover) !important;
    }

    [data-testid="stToggle"] p,
    [data-testid="stToggle"] span,
    [data-testid="stCheckbox"] p,
    [data-testid="stCheckbox"] span {
        color: var(--ciq-text) !important;
        font-weight: 500 !important;
    }

    /* Expanders (Supporting Sources & Evaluation Questions) */
    [data-testid="stExpander"] {
        background-color: var(--ciq-surface) !important;
        border: 1px solid var(--ciq-border) !important;
        border-radius: 12px !important;
        overflow: hidden;
    }
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] summary svg {
        background-color: var(--ciq-surface-alt) !important;
        color: var(--ciq-text) !important;
        fill: var(--ciq-text) !important;
        font-weight: 600 !important;
    }
    [data-testid="stExpander"] summary:hover {
        background-color: var(--ciq-active-bg) !important;
    }
    [data-testid="stExpanderDetails"] {
        background-color: var(--ciq-surface) !important;
        color: var(--ciq-text) !important;
    }

    /* File Uploader */
    [data-testid="stFileUploaderDropzone"] {
        background-color: var(--ciq-surface) !important;
        border: 1.5px dashed #94A3B8 !important;
        border-radius: 12px !important;
        color: var(--ciq-text) !important;
    }
    [data-testid="stFileUploaderDropzone"] span,
    [data-testid="stFileUploaderDropzone"] small,
    [data-testid="stFileUploaderDropzone"] p,
    [data-testid="stFileUploaderDropzone"] div {
        color: var(--ciq-status-text) !important;
    }
    [data-testid="stFileUploaderDropzone"] button {
        background-color: var(--ciq-btn-sec-bg) !important;
        color: var(--ciq-text) !important;
        border: 1px solid var(--ciq-border) !important;
        font-weight: 600 !important;
    }

    /* Forms & Dataframes */
    [data-testid="stForm"] {
        background-color: var(--ciq-surface) !important;
        border: 1px solid var(--ciq-border) !important;
        border-radius: 14px !important;
        padding: 12px 14px !important;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04) !important;
    }
    [data-testid="stDataFrame"] {
        background-color: var(--ciq-surface) !important;
        border: 1px solid var(--ciq-border) !important;
        border-radius: 12px !important;
        overflow: hidden;
    }

    /* --------------------------------------------------------------
       Alerts (st.info / st.success / st.warning / st.error)
       Explicit LIGHT backgrounds + DARK text (fixes dark alert boxes!)
       -------------------------------------------------------------- */
    [data-testid="stAlert"],
    [data-testid="stAlertContainer"],
    div[data-baseweb="notification"] {
        background-color: var(--ciq-active-bg) !important;
        border: 1px solid var(--ciq-active-border) !important;
        border-radius: 12px !important;
        color: var(--ciq-text) !important;
    }
    [data-testid="stAlert"] p,
    [data-testid="stAlert"] li,
    [data-testid="stAlert"] span,
    [data-testid="stAlert"] strong,
    [data-testid="stAlertContainer"] p,
    [data-testid="stAlertContainer"] strong,
    div[data-baseweb="notification"] p {
        color: var(--ciq-text) !important;
        opacity: 1 !important;
    }
    [data-testid="stAlertContentInfo"]    { background-color: #EFF6FF !important; color: #1E3A8A !important; }
    [data-testid="stAlertContentSuccess"] { background-color: #F0FDF4 !important; color: #166534 !important; }
    [data-testid="stAlertContentWarning"] { background-color: #FFFBEB !important; color: #78350F !important; }
    [data-testid="stAlertContentError"]   { background-color: #FEF2F2 !important; color: #7F1D1D !important; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------
# API Helpers
# ------------------------------------------------------------------
def api_get(path: str, timeout: int = 15) -> Optional[Dict]:
    try:
        resp = requests.get(f"{BACKEND_URL}{path}", timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


def api_post(path: str, payload: Dict, timeout: int = 150) -> tuple[Optional[Dict], Optional[str]]:
    try:
        resp = requests.post(f"{BACKEND_URL}{path}", json=payload, timeout=timeout)
        if resp.status_code >= 400:
            try:
                detail = resp.json().get("detail", resp.text)
            except Exception:
                detail = resp.text
            return None, str(detail)
        return resp.json(), None
    except requests.exceptions.ConnectionError:
        return None, (
            f"Cannot reach CampusIQ backend at {BACKEND_URL}. "
            "Start it with: ./run.sh (or python -m app.main)."
        )
    except Exception as exc:
        return None, str(exc)


def api_delete(path: str, timeout: int = 30) -> tuple[Optional[Dict], Optional[str]]:
    try:
        resp = requests.delete(f"{BACKEND_URL}{path}", timeout=timeout)
        if resp.status_code >= 400:
            return None, resp.json().get("detail", resp.text)
        return resp.json(), None
    except Exception as exc:
        return None, str(exc)


def render_metric(label: str, value: str, sub: str = "") -> None:
    st.markdown(
        f"""
        <div class="ciq-metric">
            <div class="ciq-metric-label">{label}</div>
            <div class="ciq-metric-value">{value}</div>
            <div class="ciq-metric-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def evidence_badge_html(level: str) -> str:
    cls_map = {
        "Strong": "pill-green",
        "Moderate": "pill-amber",
        "Insufficient": "pill-red",
    }
    cls = cls_map.get(level, "pill-slate")
    return f'<span class="ciq-pill {cls}">Evidence: {level}</span>'


def export_chat_txt(messages: List[Dict]) -> bytes:
    lines = [
        "CampusIQ — Conversation Export",
        f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Model: {OLLAMA_MODEL} (Local On-Device via Ollama)",
        "=" * 60,
        "",
    ]
    for i, msg in enumerate(messages, start=1):
        lines.append(f"Q{i}: {msg['question']}")
        lines.append(f"A{i}: {msg['answer']}")
        ev = msg.get("evidence") or {}
        lines.append(f"Evidence Level: {ev.get('level', 'N/A')} (top sim: {ev.get('top_similarity', 0):.2f})")
        cits = msg.get("citations") or []
        if cits:
            pages = ", ".join(f"{c['doc_name']} p.{c['page_number']}" for c in cits)
            lines.append(f"Sources: {pages}")
        lines.append(f"Latency: {msg.get('total_latency_s', 0):.2f}s")
        lines.append("-" * 60)
        lines.append("")
    return "\n".join(lines).encode("utf-8")


def export_chat_csv(messages: List[Dict]) -> bytes:
    rows = []
    for msg in messages:
        cits = msg.get("citations") or []
        ev = msg.get("evidence") or {}
        rows.append(
            {
                "query_id": msg.get("query_id", ""),
                "question": msg.get("question", ""),
                "answer": msg.get("answer", ""),
                "evidence_level": ev.get("level", ""),
                "top_similarity": ev.get("top_similarity", ""),
                "cited_pages": ", ".join(str(c.get("page_number")) for c in cits),
                "abstained": msg.get("abstained", False),
                "latency_s": msg.get("total_latency_s", 0.0),
                "feedback": msg.get("feedback", ""),
            }
        )
    buf = io.StringIO()
    pd.DataFrame(rows).to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


# ------------------------------------------------------------------
# Session State
# ------------------------------------------------------------------
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# ------------------------------------------------------------------
# Sidebar Navigation & Local Status
# ------------------------------------------------------------------
status_data = api_get("/status")

with st.sidebar:
    st.markdown(
        """
        <div class="ciq-brand">
            <p class="ciq-brand-title">🎓 CampusIQ</p>
            <p class="ciq-brand-sub">Private. Local. Intelligent.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.radio(
        "Navigation",
        [
            "Home / Chat",
            "Document Library",
            "Analytics Dashboard",
            "Evaluation",
            "About / Technical Details",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("**System Status (Local)**")
    if status_data:
        ollama_info = status_data.get("ollama") or {}
        vs_info = status_data.get("vector_store") or {}
        mem_info = status_data.get("memory") or {}

        if ollama_info.get("model_available"):
            st.markdown(
                f'<span class="ciq-pill pill-green">● LLM Ready</span> '
                f'<span class="ciq-pill pill-blue">{ollama_info.get("target_model")}</span>',
                unsafe_allow_html=True,
            )
        elif ollama_info.get("ollama_running"):
            st.markdown('<span class="ciq-pill pill-amber">● Model Missing</span>', unsafe_allow_html=True)
            st.caption(f"Run: `ollama pull {OLLAMA_MODEL}`")
        else:
            st.markdown('<span class="ciq-pill pill-red">● Ollama Offline</span>', unsafe_allow_html=True)
            st.caption("Run: `ollama serve`")

        st.caption(
            f"Docs: **{vs_info.get('document_count', 0)}** | "
            f"Chunks: **{vs_info.get('total_chunks', 0)}**\n\n"
            f"Chunk Size: **{vs_info.get('chunk_size', 500)}** tokens | "
            f"Top-K: **{vs_info.get('top_k', 4)}**\n\n"
            f"App RAM: **{mem_info.get('app_rss_mb', 0):.0f} MB** | "
            f"Ollama RAM: **{mem_info.get('ollama_rss_mb', 0):.0f} MB**"
        )
    else:
        st.markdown('<span class="ciq-pill pill-red">● Backend Offline</span>', unsafe_allow_html=True)
        st.caption(f"Expected FastAPI at `{BACKEND_URL}`")

    st.markdown(
        """
        <div class="ciq-privacy-box">
            <strong>🔒 Local Privacy Mode</strong><br/>
            PDF parsing, embeddings, vector search, and LLM answers all run
            on this laptop (<code>127.0.0.1</code>). Zero cloud LLM calls.
        </div>
        """,
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------
# PAGE 1: HOME / CHAT
# ------------------------------------------------------------------
def render_chat_page() -> None:
    st.markdown(
        """
        <div class="ciq-hero">
            <h1>Welcome to CampusIQ</h1>
            <p>Ask questions about your university curriculum and get grounded answers
            with exact page references and verifiable passages directly from your documents.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not status_data:
        st.error(
            f"CampusIQ backend is not running at `{BACKEND_URL}`. "
            "Launch it using `./run.sh` or `python -m app.main`."
        )
        return

    ollama_info = status_data.get("ollama") or {}
    if not ollama_info.get("ollama_running") or not ollama_info.get("model_available"):
        st.warning(str(ollama_info.get("error") or "Local Ollama model is not ready."))

    # Top controls row
    docs_resp = api_get("/documents") or {"documents": []}
    doc_options = {"All Indexed Documents": None}
    for d in docs_resp.get("documents", []):
        doc_options[f"{d['file_name']} ({d['total_pages']} pages)"] = d["doc_id"]

    ctrl1, ctrl2, ctrl3, ctrl4, ctrl5 = st.columns([2.2, 1.0, 1.1, 1.0, 1.0])
    with ctrl1:
        selected_doc_label = st.selectbox(
            "Document Scope",
            list(doc_options.keys()),
            label_visibility="collapsed",
        )
        selected_doc_id = doc_options[selected_doc_label]
    with ctrl2:
        top_k = st.selectbox("Top-K", [3, 4, 5, 6], index=1, label_visibility="collapsed")
    with ctrl3:
        explain_simply = st.toggle("Explain simply", value=False)
    with ctrl4:
        if st.button("Clear chat", use_container_width=True):
            st.session_state.chat_messages = []
            st.rerun()
    with ctrl5:
        if st.session_state.chat_messages:
            with st.popover("Export", use_container_width=True):
                st.download_button(
                    "Download TXT",
                    data=export_chat_txt(st.session_state.chat_messages),
                    file_name="campusiq_chat.txt",
                    mime="text/plain",
                    use_container_width=True,
                )
                st.download_button(
                    "Download CSV",
                    data=export_chat_csv(st.session_state.chat_messages),
                    file_name="campusiq_chat.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

    # Suggested questions when chat is empty
    if not st.session_state.chat_messages:
        st.markdown("##### Suggested questions")
        suggestions = [
            "What is the total number of credits required for the B.Tech CSE degree?",
            "How many weeks is the mandatory Student Induction Program?",
            "What topics are covered in the Database Management Systems course?",
            "What is the tuition fee for B.Tech students? (Not in doc test)",
        ]
        scols = st.columns(2)
        for idx, s in enumerate(suggestions):
            with scols[idx % 2]:
                if st.button(s, key=f"sug_{idx}", use_container_width=True):
                    st.session_state.pending_question = s
                    st.rerun()

    # Render conversation history with side-by-side citations
    for idx, msg in enumerate(st.session_state.chat_messages):
        st.markdown(
            f'<div class="ciq-user-box">🧑‍🎓 {msg["question"]}</div>',
            unsafe_allow_html=True,
        )

        ans_col, src_col = st.columns([1.45, 1.0])
        with ans_col:
            ev = msg.get("evidence") or {}
            level = str(ev.get("level", "Insufficient"))
            cc = msg.get("citation_check") or {}

            badges = evidence_badge_html(level)
            if msg.get("abstained"):
                badges += '<span class="ciq-pill pill-slate">No-Answer Guard</span>'
            if msg.get("explain_simply"):
                badges += '<span class="ciq-pill pill-blue">Simple Mode</span>'
            if cc.get("has_fabricated_page"):
                badges += '<span class="ciq-pill pill-red">⚠ Check Page Ref</span>'
            badges += f'<span class="ciq-pill pill-slate">⏱ {msg.get("total_latency_s", 0):.2f}s</span>'

            st.markdown(badges, unsafe_allow_html=True)
            st.markdown(
                f'<div class="ciq-answer-box">{msg["answer"]}</div>',
                unsafe_allow_html=True,
            )

            # Feedback buttons
            fb_col1, fb_col2, fb_col3 = st.columns([0.55, 0.55, 2.0])
            qid = msg.get("query_id", f"q_{idx}")
            current_fb = msg.get("feedback")
            with fb_col1:
                if st.button(
                    "👍 Helpful" if current_fb != "helpful" else "👍 Saved",
                    key=f"up_{qid}_{idx}",
                    use_container_width=True,
                ):
                    api_post("/feedback", {"query_id": qid, "rating": "helpful"})
                    st.session_state.chat_messages[idx]["feedback"] = "helpful"
                    st.rerun()
            with fb_col2:
                if st.button(
                    "👎 Incorrect" if current_fb != "incorrect" else "👎 Flagged",
                    key=f"down_{qid}_{idx}",
                    use_container_width=True,
                ):
                    api_post("/feedback", {"query_id": qid, "rating": "incorrect"})
                    st.session_state.chat_messages[idx]["feedback"] = "incorrect"
                    st.rerun()
            with fb_col3:
                st.caption(
                    f"Retrieval similarity: {ev.get('top_similarity', 0):.2f} "
                    "(heuristic evidence indicator, not a probability)"
                )

        with src_col:
            cits = msg.get("citations") or []
            st.markdown(f"**Supporting Sources ({len(cits)})**")
            if not cits:
                st.caption("No supporting passages retrieved.")
            else:
                for c in cits:
                    printed_lbl = f" (printed p. {c['printed_page']})" if c.get("printed_page") else ""
                    label = f"PDF Page {c['page_number']}{printed_lbl} · {c['doc_name']} (sim {c['similarity']:.2f})"
                    with st.expander(label, expanded=(c["rank"] == 1)):
                        st.markdown(
                            f'<div class="ciq-citation-card">{c["full_text"]}</div>',
                            unsafe_allow_html=True,
                        )
        st.markdown("")

    # Input bar
    with st.form("chat_form", clear_on_submit=True):
        inp_col, btn_col = st.columns([5, 1])
        with inp_col:
            user_question = st.text_input(
                "Ask CampusIQ",
                placeholder="Ask a question about your uploaded university curriculum...",
                label_visibility="collapsed",
            )
        with btn_col:
            submitted = st.form_submit_button("Send", type="primary", use_container_width=True)

    active_question = None
    if st.session_state.pending_question:
        active_question = st.session_state.pending_question
        st.session_state.pending_question = None
    elif submitted and user_question.strip():
        active_question = user_question.strip()

    if active_question:
        # Build compact follow-up history from prior messages
        history = []
        for m in st.session_state.chat_messages[-2:]:
            history.append({"role": "user", "content": m["question"]})
            history.append({"role": "assistant", "content": m["answer"]})

        with st.spinner("Searching document locally and generating cited answer..."):
            resp, err = api_post(
                "/chat",
                {
                    "question": active_question,
                    "history": history,
                    "top_k": int(top_k),
                    "doc_id": selected_doc_id,
                    "explain_simply": bool(explain_simply),
                },
            )
        if err:
            st.error(err)
        elif resp:
            resp["feedback"] = None
            st.session_state.chat_messages.append(resp)
            st.rerun()


# ------------------------------------------------------------------
# PAGE 2: DOCUMENT LIBRARY
# ------------------------------------------------------------------
def render_documents_page() -> None:
    st.markdown(
        """
        <div class="ciq-hero">
            <h1>Document Library</h1>
            <p>Manage public academic PDFs indexed in your local ChromaDB vector store.
            All extraction, chunking, and embedding happen directly on this device.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    docs_resp = api_get("/documents")
    if not docs_resp:
        st.error(f"Could not connect to backend at `{BACKEND_URL}`.")
        return

    docs = docs_resp.get("documents") or []
    k1, k2, k3 = st.columns(3)
    with k1:
        render_metric("Indexed Documents", str(len(docs)), "Public academic PDFs")
    with k2:
        total_pages = sum(int(d.get("total_pages", 0)) for d in docs)
        render_metric("Total Pages", str(total_pages), "Page numbers preserved")
    with k3:
        render_metric("Vector Chunks", str(docs_resp.get("total_chunks", 0)), "Stored in local ChromaDB")

    st.markdown("### Upload a Public Academic PDF")
    st.caption(
        "Accepted: public syllabi, model curricula, academic regulations, or course handbooks (PDF, max 50 MB). "
        "Please do not upload confidential student or personal records."
    )
    up_col, btn_col = st.columns([3, 1])
    with up_col:
        uploaded = st.file_uploader("Upload PDF", type=["pdf"], label_visibility="collapsed")
    with btn_col:
        if st.button("Process & Index", type="primary", use_container_width=True, disabled=uploaded is None):
            if uploaded is not None:
                with st.spinner(f"Extracting, chunking, and embedding '{uploaded.name}' locally..."):
                    try:
                        resp = requests.post(
                            f"{BACKEND_URL}/documents/upload",
                            files={"file": (uploaded.name, uploaded.getvalue(), "application/pdf")},
                            timeout=300,
                        )
                        if resp.status_code >= 400:
                            st.error(resp.json().get("detail", resp.text))
                        else:
                            doc_rec = resp.json().get("document") or {}
                            st.success(
                                f"Indexed **{doc_rec.get('file_name')}**: "
                                f"{doc_rec.get('total_pages')} pages → {doc_rec.get('num_chunks')} chunks "
                                f"in {doc_rec.get('ingestion_time_s')}s."
                            )
                            st.rerun()
                    except Exception as exc:
                        st.error(f"Upload failed: {exc}")

    st.markdown("### Indexed Documents")
    if not docs:
        st.info("No documents indexed yet. Upload a PDF above to begin.")
    else:
        for d in docs:
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([2.6, 1.0, 1.1, 0.8])
                with c1:
                    st.markdown(f"**📄 {d['file_name']}**")
                    st.caption(
                        f"Status: `{d.get('status', 'Ready')}` · "
                        f"Size: `{d.get('file_size_mb', 0)} MB` · "
                        f"Chunk config: `{d.get('chunk_size')} / {d.get('chunk_overlap')}` tokens"
                    )
                with c2:
                    st.metric("Pages", d.get("total_pages", 0))
                with c3:
                    st.metric("Chunks", d.get("num_chunks", 0))
                with c4:
                    if st.button("Remove", key=f"del_{d['doc_id']}", use_container_width=True):
                        _, err = api_delete(f"/documents/{d['doc_id']}")
                        if err:
                            st.error(err)
                        else:
                            st.success(f"Removed {d['file_name']}.")
                            st.rerun()

    st.markdown("### Rebuild Vector Index")
    r1, r2, r3 = st.columns([1.2, 1.2, 1.4])
    with r1:
        new_chunk_size = st.number_input("Chunk Size (tokens)", min_value=200, max_value=1500, value=500, step=50)
    with r2:
        new_overlap = st.number_input("Chunk Overlap (tokens)", min_value=0, max_value=400, value=100, step=25)
    with r3:
        st.markdown("<br/>", unsafe_allow_html=True)
        if st.button("Rebuild Index", use_container_width=True):
            with st.spinner("Re-indexing all documents with new chunk configuration..."):
                resp, err = api_post(
                    "/documents/rebuild",
                    {"chunk_size": int(new_chunk_size), "chunk_overlap": int(new_overlap)},
                    timeout=300,
                )
            if err:
                st.error(err)
            elif resp:
                st.success(
                    f"Rebuilt {resp.get('rebuilt_documents')} document(s) into "
                    f"{resp.get('total_chunks')} chunks in {resp.get('duration_s')}s."
                )
                st.rerun()


# ------------------------------------------------------------------
# PAGE 3: ANALYTICS DASHBOARD
# ------------------------------------------------------------------
def render_analytics_page() -> None:
    st.markdown(
        """
        <div class="ciq-hero">
            <h1>Analytics Dashboard</h1>
            <p>Live operational metrics computed strictly from real CampusIQ queries
            and saved benchmark evaluations. No placeholder or fabricated numbers.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    analytics = api_get("/analytics")
    eval_data = api_get("/evaluation/latest") or {}
    if not analytics:
        st.error(f"Could not connect to backend at `{BACKEND_URL}`.")
        return

    mem = analytics.get("memory") or {}
    best_summary = eval_data.get("baseline_summary") or eval_data.get("improved_summary") or {}
    eval_acc = best_summary.get("answer_accuracy_pct")
    eval_unsup = best_summary.get("unsupported_claim_rate_pct")

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        render_metric(
            "Live Queries Asked",
            str(analytics.get("total_questions", 0)),
            f"{analytics.get('answered_questions', 0)} answered · {analytics.get('abstained_questions', 0)} abstained",
        )
    with m2:
        render_metric(
            "Avg Response Time",
            f"{analytics.get('avg_total_latency_s', 0):.2f}s",
            f"Retrieval: {analytics.get('avg_retrieval_latency_s', 0):.3f}s",
        )
    with m3:
        acc_str = f"{eval_acc:.1f}%" if eval_acc is not None else "Not run"
        chunk_lbl = best_summary.get("chunk_size", 500)
        unsup_str = f"Unsupported: {eval_unsup:.1f}% ({chunk_lbl} tok)" if eval_unsup is not None else "Run eval benchmark"
        render_metric("Benchmark Accuracy", acc_str, unsup_str)
    with m4:
        render_metric(
            "Local RAM Footprint",
            f"{mem.get('combined_rss_mb', 0):.0f} MB",
            f"App {mem.get('app_rss_mb', 0):.0f} MB · Ollama {mem.get('ollama_rss_mb', 0):.0f} MB",
        )

    st.markdown("")
    m5, m6, m7, m8 = st.columns(4)
    with m5:
        render_metric("Avg Similarity", f"{analytics.get('avg_top_similarity', 0):.2f}", "Cosine similarity (top-1)")
    with m6:
        render_metric("Fabricated Page Rate", f"{analytics.get('fabricated_page_rate_pct', 0):.1f}%", "Pages not in retrieved set")
    with m7:
        render_metric("Helpful Feedback", str(analytics.get("helpful_count", 0)), "User thumbs-up count")
    with m8:
        render_metric("Incorrect Flagged", str(analytics.get("incorrect_count", 0)), "User thumbs-down count")

    st.markdown("### Visual Performance Overview")
    c_left, c_right = st.columns(2)

    recent = analytics.get("recent_queries") or []
    with c_left:
        breakdown = analytics.get("evidence_breakdown") or {}
        bdf = pd.DataFrame(
            {"Evidence Level": list(breakdown.keys()), "Queries": list(breakdown.values())}
        )
        fig = px.bar(
            bdf,
            x="Evidence Level",
            y="Queries",
            color="Evidence Level",
            color_discrete_map={
                "Strong": "#16A34A",
                "Moderate": "#D97706",
                "Insufficient": "#DC2626",
            },
            title="Evidence Strength Distribution (Live Queries)",
        )
        fig.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            font=dict(color="#1E293B"),
            title_font=dict(color="#0F172A"),
            showlegend=False,
            height=320,
            margin=dict(l=20, r=20, t=50, b=20),
        )
        st.plotly_chart(fig, use_container_width=True)

    with c_right:
        if recent:
            qdf = pd.DataFrame(recent).copy()
            qdf["idx"] = range(1, len(qdf) + 1)
            fig2 = px.bar(
                qdf.iloc[::-1].tail(15),
                x="idx",
                y=["retrieval_latency_s", "llm_latency_s"],
                title="Latency Breakdown (Recent Live Queries)",
                labels={"value": "Seconds", "idx": "Query #", "variable": "Stage"},
                color_discrete_map={
                    "retrieval_latency_s": "#60A5FA",
                    "llm_latency_s": "#1E40AF",
                },
            )
            fig2.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                font=dict(color="#1E293B"),
                title_font=dict(color="#0F172A"),
                height=320,
                barmode="stack",
                margin=dict(l=20, r=20, t=50, b=20),
            )
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("Ask a few questions on Home / Chat to populate the live latency chart.")

    if recent:
        st.markdown("### Recent Query Log")
        rdf = pd.DataFrame(recent)[
            [
                "query_id",
                "question",
                "evidence_level",
                "top_similarity",
                "abstained",
                "has_fabricated_page",
                "total_latency_s",
                "feedback",
            ]
        ]
        st.dataframe(rdf, use_container_width=True, hide_index=True)


# ------------------------------------------------------------------
# PAGE 4: EVALUATION
# ------------------------------------------------------------------
def render_evaluation_page() -> None:
    st.markdown(
        """
        <div class="ciq-hero">
            <h1>Evaluation & Improvement Experiment</h1>
            <p>Reproducible 25-question benchmark (10 easy, 10 difficult, 5 unanswerable).
            Controlled one-variable comparison: <strong>Chunk Size 500 vs 800 tokens</strong>.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    eval_data = api_get("/evaluation/latest") or {}
    base_sum = eval_data.get("baseline_summary")
    imp_sum = eval_data.get("improved_summary")
    base_res = eval_data.get("baseline_results") or []
    imp_res = eval_data.get("improved_results") or []

    if not base_sum and not imp_sum:
        st.warning("No saved evaluation results found yet. Run `python evaluation/run_evaluation.py` or trigger below.")

    if base_sum and imp_sum:
        st.markdown("### Before-and-After Comparison Table")
        comp_rows = [
            {
                "Metric": "Chunk Size (tokens — changed variable)",
                "Baseline (500 tok)": str(base_sum.get("chunk_size")),
                "Experiment (800 tok)": str(imp_sum.get("chunk_size")),
                "Delta": f"+{int(imp_sum.get('chunk_size', 0)) - int(base_sum.get('chunk_size', 0))}",
            },
            {
                "Metric": "Answer Accuracy (%)",
                "Baseline (500 tok)": f"{base_sum.get('answer_accuracy_pct', 0):.1f}%",
                "Experiment (800 tok)": f"{imp_sum.get('answer_accuracy_pct', 0):.1f}%",
                "Delta": f"{imp_sum.get('answer_accuracy_pct', 0) - base_sum.get('answer_accuracy_pct', 0):+.1f} pp",
            },
            {
                "Metric": "Retrieval Hit Rate (%)",
                "Baseline (500 tok)": f"{base_sum.get('retrieval_hit_rate_pct', 0):.1f}%",
                "Experiment (800 tok)": f"{imp_sum.get('retrieval_hit_rate_pct', 0):.1f}%",
                "Delta": f"{imp_sum.get('retrieval_hit_rate_pct', 0) - base_sum.get('retrieval_hit_rate_pct', 0):+.1f} pp",
            },
            {
                "Metric": "Citation Correctness (%)",
                "Baseline (500 tok)": f"{base_sum.get('citation_correctness_pct', 0):.1f}%",
                "Experiment (800 tok)": f"{imp_sum.get('citation_correctness_pct', 0):.1f}%",
                "Delta": f"{imp_sum.get('citation_correctness_pct', 0) - base_sum.get('citation_correctness_pct', 0):+.1f} pp",
            },
            {
                "Metric": "Abstention Accuracy on Unanswerable (%)",
                "Baseline (500 tok)": f"{base_sum.get('abstention_accuracy_pct', 0):.1f}%",
                "Experiment (800 tok)": f"{imp_sum.get('abstention_accuracy_pct', 0):.1f}%",
                "Delta": f"{imp_sum.get('abstention_accuracy_pct', 0) - base_sum.get('abstention_accuracy_pct', 0):+.1f} pp",
            },
            {
                "Metric": "Unsupported Claim Rate (%)",
                "Baseline (500 tok)": f"{base_sum.get('unsupported_claim_rate_pct', 0):.1f}%",
                "Experiment (800 tok)": f"{imp_sum.get('unsupported_claim_rate_pct', 0):.1f}%",
                "Delta": f"{imp_sum.get('unsupported_claim_rate_pct', 0) - base_sum.get('unsupported_claim_rate_pct', 0):+.1f} pp",
            },
            {
                "Metric": "Average Total Latency (s)",
                "Baseline (500 tok)": f"{base_sum.get('avg_total_latency_s', 0):.2f}s",
                "Experiment (800 tok)": f"{imp_sum.get('avg_total_latency_s', 0):.2f}s",
                "Delta": f"{imp_sum.get('avg_total_latency_s', 0) - base_sum.get('avg_total_latency_s', 0):+.2f}s",
            },
            {
                "Metric": "Avg App RSS / Ollama RSS (MB)",
                "Baseline (500 tok)": f"{base_sum.get('avg_app_rss_mb', 0):.0f} / {base_sum.get('avg_ollama_rss_mb', 0):.0f}",
                "Experiment (800 tok)": f"{imp_sum.get('avg_app_rss_mb', 0):.0f} / {imp_sum.get('ollama_rss_mb', imp_sum.get('avg_ollama_rss_mb', 0)):.0f}",
                "Delta": "Measured separately",
            },
        ]
        st.dataframe(pd.DataFrame(comp_rows), use_container_width=True, hide_index=True)

        # Comparison bar chart
        chart_df = pd.DataFrame(
            [
                {"Metric": "Answer Accuracy", "Config": "Baseline (500 tok)", "Percent": base_sum.get("answer_accuracy_pct", 0)},
                {"Metric": "Answer Accuracy", "Config": "Experiment (800 tok)", "Percent": imp_sum.get("answer_accuracy_pct", 0)},
                {"Metric": "Retrieval Hit", "Config": "Baseline (500 tok)", "Percent": base_sum.get("retrieval_hit_rate_pct", 0)},
                {"Metric": "Retrieval Hit", "Config": "Experiment (800 tok)", "Percent": imp_sum.get("retrieval_hit_rate_pct", 0)},
                {"Metric": "Citation Valid", "Config": "Baseline (500 tok)", "Percent": base_sum.get("citation_correctness_pct", 0)},
                {"Metric": "Citation Valid", "Config": "Experiment (800 tok)", "Percent": imp_sum.get("citation_correctness_pct", 0)},
                {"Metric": "Abstention", "Config": "Baseline (500 tok)", "Percent": base_sum.get("abstention_accuracy_pct", 0)},
                {"Metric": "Abstention", "Config": "Experiment (800 tok)", "Percent": imp_sum.get("abstention_accuracy_pct", 0)},
                {"Metric": "Unsupported Claims", "Config": "Baseline (500 tok)", "Percent": base_sum.get("unsupported_claim_rate_pct", 0)},
                {"Metric": "Unsupported Claims", "Config": "Experiment (800 tok)", "Percent": imp_sum.get("unsupported_claim_rate_pct", 0)},
            ]
        )
        fig = px.bar(
            chart_df,
            x="Metric",
            y="Percent",
            color="Config",
            barmode="group",
            color_discrete_map={"Baseline (500 tok)": "#2563EB", "Experiment (800 tok)": "#94A3B8"},
            title="Baseline (500 tok) vs Experiment (800 tok) (%)",
        )
        fig.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            font=dict(color="#1E293B"),
            title_font=dict(color="#0F172A"),
            height=360,
        )
        st.plotly_chart(fig, use_container_width=True)

    # Detailed 25-question viewer
    view_choice = st.radio(
        "Inspect Run Details",
        ["Baseline (500 tokens — Retained)", "Experiment (800 tokens)"],
        horizontal=True,
    )
    active_rows = imp_res if "800" in view_choice else base_res
    if active_rows:
        st.markdown(f"### Detailed Results — {view_choice} ({len(active_rows)} questions)")
        filter_diff = st.selectbox("Filter Difficulty", ["All", "easy", "difficult", "unanswerable"])
        filtered = [r for r in active_rows if filter_diff == "All" or r.get("difficulty") == filter_diff]
        for r in filtered:
            status_tag = "PASS" if r.get("is_correct") else "FAIL"
            badge_cls = "pill-green" if r.get("is_correct") else "pill-red"
            unsup_tag = '<span class="ciq-pill pill-amber">Unsupported Flag</span>' if r.get("has_unsupported_claim") else ""
            header = f"{r['id']} [{r['difficulty'].upper()}] — {r['question']}"
            with st.expander(f"{status_tag} | {header}"):
                st.markdown(
                    f'<span class="ciq-pill {badge_cls}">{status_tag}</span>'
                    f'<span class="ciq-pill pill-blue">Retrieval Hit: {r.get("retrieval_hit")}</span>'
                    f'<span class="ciq-pill pill-slate">Latency: {r.get("total_latency_s", 0):.2f}s</span>'
                    f'{unsup_tag}',
                    unsafe_allow_html=True,
                )
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Expected Answer**")
                    st.write(r.get("expected_answer", ""))
                    st.caption(f"Expected pages: {r.get('expected_pages')}")
                with c2:
                    st.markdown("**Actual Model Answer**")
                    st.write(r.get("actual_answer", ""))
                    st.caption(
                        f"Retrieved pages: {r.get('retrieved_pages')} | "
                        f"Cited pages: {r.get('cited_pages')} | "
                        f"Grade note: {r.get('grade_reason', '')}"
                    )

    # Re-run benchmark button (Evaluation Mode original feature)
    st.markdown("---")
    st.markdown("### Run Benchmark Live (Evaluation Mode)")
    st.caption("Warning: Running 25 local LLM inferences on an 8 GB M3 Mac takes ~2–5 minutes.")
    rc1, rc2, rc3 = st.columns([1.2, 1.2, 1.2])
    with rc1:
        run_chunk = st.number_input("Benchmark Chunk Size", 300, 1200, 500, step=100)
    with rc2:
        run_label = st.selectbox("Save As", ["baseline", "improved", "custom"])
    with rc3:
        st.markdown("<br/>", unsafe_allow_html=True)
        if st.button("Run 25-Question Benchmark", type="primary", use_container_width=True):
            with st.spinner("Running all 25 questions locally through Qwen3 1.7B..."):
                resp, err = api_post(
                    f"/evaluation/run?chunk_size={int(run_chunk)}&label={run_label}",
                    {},
                    timeout=900,
                )
            if err:
                st.error(err)
            else:
                st.success(f"Completed '{run_label}' run!")
                st.rerun()


# ------------------------------------------------------------------
# PAGE 5: ABOUT / TECHNICAL DETAILS
# ------------------------------------------------------------------
def render_about_page() -> None:
    st.markdown(
        """
        <div class="ciq-hero">
            <h1>About CampusIQ & Technical Architecture</h1>
            <p>A transparent, beginner-friendly guide to every model, component, and privacy
            guarantee inside this private on-device university assistant.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            """
            <div class="ciq-card">
                <h3>What is an LLM?</h3>
                <p>A <strong>Large Language Model (LLM)</strong> predicts text based on patterns learned
                from training data. CampusIQ uses <strong>Qwen3 1.7B</strong> — a compact open-source
                model with 1.7 billion parameters (well under 4B), small enough to run smoothly inside
                an 8 GB MacBook Air M3 using Ollama.</p>
            </div>
            <div class="ciq-card">
                <h3>What is RAG?</h3>
                <p><strong>Retrieval-Augmented Generation (RAG)</strong> means the model does not rely
                on memory alone. First, CampusIQ searches your uploaded PDF for the most relevant
                passages. Then it gives <em>only</em> those passages to Qwen3 1.7B and instructs it
                to answer strictly from them with page numbers.</p>
            </div>
            <div class="ciq-card">
                <h3>How Embeddings & Retrieval Work</h3>
                <p>Each PDF chunk is converted into a 384-number meaning vector (an <strong>embedding</strong>)
                using <code>all-MiniLM-L6-v2</code> running locally on CPU. When you ask a question,
                your question is converted into a vector too. <strong>ChromaDB</strong> finds the chunks
                whose vectors are closest by cosine similarity.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            """
            <div class="ciq-card">
                <h3>How Local Inference Works</h3>
                <p><strong>Ollama</strong> hosts the quantized Qwen3 1.7B weights locally at
                <code>http://127.0.0.1:11434</code>. Your FastAPI backend talks exclusively to
                <code>localhost</code>. There is no OpenAI, Gemini, or Claude API key anywhere in the codebase.</p>
            </div>
            <div class="ciq-card">
                <h3>Privacy Boundary (Honest Breakdown)</h3>
                <ul>
                    <li><strong>Local Execution After Setup:</strong> Document processing, retrieval,
                    and AI inference run locally after initial setup. Internet may be required for
                    initial dependency and model downloads (Ollama, <code>qwen3:1.7b</code>,
                    <code>all-MiniLM-L6-v2</code>, and optional <code>tiktoken</code> cache).</li>
                    <li><strong>Data Privacy:</strong> Uploaded PDF text, embeddings, query logs,
                    feedback, and exports stay on this machine (<code>127.0.0.1</code>) and are
                    never sent to any external LLM or embedding API.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("### Active Model & Stack Specs")
        spec_df = pd.DataFrame(
            [{"Property": k.replace("_", " ").title(), "Value": str(v)} for k, v in MODEL_METADATA.items()]
        )
        st.dataframe(spec_df, use_container_width=True, hide_index=True)

    st.markdown("### Tech Stack Summary")
    stack_cols = st.columns(4)
    with stack_cols[0]:
        st.info("**LLM Runtime**\n\nOllama + Qwen3 1.7B\n(Apache 2.0, Q4_K_M)")
    with stack_cols[1]:
        st.info("**RAG & Storage**\n\nPyMuPDF + Sentence Transformers + ChromaDB")
    with stack_cols[2]:
        st.info("**Backend API**\n\nPython + FastAPI + Pydantic + psutil")
    with stack_cols[3]:
        st.info("**Frontend UI**\n\nStreamlit + Custom CSS + Plotly")


# ------------------------------------------------------------------
# Route Active Page
# ------------------------------------------------------------------
if page == "Home / Chat":
    render_chat_page()
elif page == "Document Library":
    render_documents_page()
elif page == "Analytics Dashboard":
    render_analytics_page()
elif page == "Evaluation":
    render_evaluation_page()
elif page == "About / Technical Details":
    render_about_page()
