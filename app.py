"""Trending Topic & Editorial Research Finder - Dashboard Streamlit.

Entry point UI:
- Sidebar kontrol (mode gelap, kategori, topik kustom, filter sumber, slider, tombol riset)
- Penarikan data ter-cache (@st.cache_data ttl=3600) + paksa refresh
- Kartu tren editorial dengan skor, referensi, dan sudut pandang solusi
- Ekspor kalender editorial ke Excel (.xlsx)
"""

from __future__ import annotations

import hashlib
import html
import io
from datetime import datetime
from typing import Any

import pandas as pd
import streamlit as st

import scraper_engine
import text_mining
from config_categories import (
    CATEGORY_LABELS,
    CATEGORY_ORDER,
    CUSTOM_CATEGORY_KEY,
    SOURCE_FILTERS,
    get_category_label,
    get_image_keywords,
    get_perspective,
)

# ---------------------------------------------------------------------------
# Konfigurasi halaman
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Trending Topic & Editorial Research Finder",
    layout="wide",
    initial_sidebar_state="auto",
)

CATEGORY_STATE_KEY = "selected_categories_v2"

if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = False
if CATEGORY_STATE_KEY not in st.session_state:
    st.session_state[CATEGORY_STATE_KEY] = []

IS_DARK_MODE = bool(st.session_state.get("dark_mode", False))

# ---------------------------------------------------------------------------
# Tema terang & gelap (CSS variables)
# ---------------------------------------------------------------------------
LIGHT_VARS = {
    "--ia-bg": "#F4F7FB",
    "--ia-surface": "#FFFFFF",
    "--ia-surface-soft": "#F8FAFC",
    "--ia-sidebar": "#FFFFFF",
    "--ia-border": "#E2E8F0",
    "--ia-border-strong": "#CBD5E1",
    "--ia-text": "#1E293B",
    "--ia-text-strong": "#0F172A",
    "--ia-text-soft": "#334155",
    "--ia-muted": "#64748B",
    "--ia-primary": "#2563EB",
    "--ia-primary-hover": "#1D4ED8",
    "--ia-link": "#1D4ED8",
    "--ia-input-bg": "#FFFFFF",
    "--ia-input-border": "#CBD5E1",
    "--ia-hover": "#F1F5F9",
    "--ia-tag-bg": "#DBEAFE",
    "--ia-tag-text": "#1E40AF",
    "--ia-code-bg": "#F1F5F9",
    "--ia-code-text": "#0F172A",
    "--ia-shadow": "rgba(15, 23, 42, 0.06)",
    "--ia-btn-bg": "#FFFFFF",
    "--ia-btn-text": "#0F172A",
    "--ia-btn-border": "#CBD5E1",
    "--ia-btn-hover-border": "#2563EB",
    "--ia-alert-bg": "#EFF6FF",
    "--ia-alert-border": "#BFDBFE",
    "--ia-alert-text": "#1E3A8A",
    "--ia-step-bg": "#EFF6FF",
    "--ia-step-text": "#1D4ED8",
    "--ia-badge-local-bg": "#ECFDF5",
    "--ia-badge-local-text": "#047857",
    "--ia-badge-local-border": "#A7F3D0",
    "--ia-badge-global-bg": "#EFF6FF",
    "--ia-badge-global-text": "#1D4ED8",
    "--ia-badge-global-border": "#BFDBFE",
    "--ia-badge-mixed-bg": "#F5F3FF",
    "--ia-badge-mixed-text": "#6D28D9",
    "--ia-badge-mixed-border": "#DDD6FE",
    "--ia-badge-cat-bg": "#F1F5F9",
    "--ia-badge-cat-text": "#334155",
    "--ia-badge-cat-border": "#CBD5E1",
    "--ia-badge-count-bg": "#F8FAFC",
    "--ia-badge-count-text": "#475569",
    "--ia-badge-count-border": "#E2E8F0",
}

DARK_VARS = {
    "--ia-bg": "#0B1220",
    "--ia-surface": "#111A2C",
    "--ia-surface-soft": "#0D1728",
    "--ia-sidebar": "#0D1626",
    "--ia-border": "#22304A",
    "--ia-border-strong": "#334155",
    "--ia-text": "#E2E8F0",
    "--ia-text-strong": "#F8FAFC",
    "--ia-text-soft": "#CBD5E1",
    "--ia-muted": "#94A3B8",
    "--ia-primary": "#2563EB",
    "--ia-primary-hover": "#1D4ED8",
    "--ia-link": "#93C5FD",
    "--ia-input-bg": "#0F1A2B",
    "--ia-input-border": "#334155",
    "--ia-hover": "#1E293B",
    "--ia-tag-bg": "#1E3A8A",
    "--ia-tag-text": "#DBEAFE",
    "--ia-code-bg": "#0B1220",
    "--ia-code-text": "#E2E8F0",
    "--ia-shadow": "rgba(0, 0, 0, 0.35)",
    "--ia-btn-bg": "#16233A",
    "--ia-btn-text": "#F1F5F9",
    "--ia-btn-border": "#3B4A63",
    "--ia-btn-hover-border": "#60A5FA",
    "--ia-alert-bg": "#0F2342",
    "--ia-alert-border": "#1E3A8A",
    "--ia-alert-text": "#BFDBFE",
    "--ia-step-bg": "#172554",
    "--ia-step-text": "#93C5FD",
    "--ia-badge-local-bg": "#052E22",
    "--ia-badge-local-text": "#6EE7B7",
    "--ia-badge-local-border": "#065F46",
    "--ia-badge-global-bg": "#172554",
    "--ia-badge-global-text": "#93C5FD",
    "--ia-badge-global-border": "#1E40AF",
    "--ia-badge-mixed-bg": "#2E1065",
    "--ia-badge-mixed-text": "#C4B5FD",
    "--ia-badge-mixed-border": "#5B21B6",
    "--ia-badge-cat-bg": "#1E293B",
    "--ia-badge-cat-text": "#CBD5E1",
    "--ia-badge-cat-border": "#334155",
    "--ia-badge-count-bg": "#16233A",
    "--ia-badge-count-text": "#CBD5E1",
    "--ia-badge-count-border": "#29364D",
}

BASE_CSS_BODY = """
* {
    box-sizing: border-box;
}
.stApp {
    background: var(--ia-bg);
    color: var(--ia-text);
}
[data-testid="stHeader"] {
    background: transparent;
}
[data-testid="stSidebar"] {
    background: var(--ia-sidebar);
    border-right: 1px solid var(--ia-border);
    color: var(--ia-text);
}
@media (min-width: 1024px) {
    [data-testid="stSidebar"][aria-expanded="true"] {
        width: 360px !important;
        min-width: 360px !important;
    }
}
[data-testid="stSidebar"] hr {
    border-color: var(--ia-border);
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4 {
    color: var(--ia-text-strong) !important;
}
.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4,
.stApp h5 {
    color: var(--ia-text-strong);
    letter-spacing: -0.01em;
}
.stMarkdown,
.stMarkdown p,
.stMarkdown li {
    color: var(--ia-text);
}
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] {
    color: var(--ia-text-soft) !important;
    font-weight: 600;
}
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
    color: var(--ia-muted) !important;
}

/* Hero */
.stApp .ia-hero {
    background: linear-gradient(135deg, #0B1220 0%, #17327A 58%, #2563EB 100%);
    border-radius: 16px;
    padding: 1.35rem 1.6rem;
    color: #FFFFFF;
    margin-bottom: 1.25rem;
    box-shadow: 0 10px 28px rgba(15, 23, 42, 0.18);
}
.stApp .ia-hero h1 {
    font-size: 1.6rem;
    line-height: 1.3;
    margin: 0 0 0.4rem 0;
    color: #FFFFFF !important;
    font-weight: 800;
    letter-spacing: -0.015em;
}
.stApp .ia-hero p {
    margin: 0;
    font-size: 0.94rem;
    line-height: 1.55;
    color: #DBEAFE !important;
    max-width: 920px;
}
.ia-hero .ia-hero-warning {
    background: rgba(245, 158, 11, 0.18);
    border: 1px solid rgba(253, 230, 138, 0.5);
    border-left: 4px solid #FBBF24;
    border-radius: 8px;
    padding: 0.6rem 0.85rem;
    margin: 0 0 0.85rem 0;
    max-width: 920px;
    color: #FEF3C7 !important;
    font-size: 0.88rem;
    line-height: 1.55;
}
.ia-hero .ia-hero-warning b {
    color: #FFFFFF !important;
    font-weight: 700;
}
.ia-hero .ia-kicker {
    display: inline-block;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    background: rgba(255, 255, 255, 0.13);
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 999px;
    padding: 0.22rem 0.68rem;
    margin-bottom: 0.7rem;
    color: #E0ECFF;
}

/* Kartu hasil */
[class*="st-key-cluster_card_"] {
    background-color: var(--ia-surface) !important;
    border-color: var(--ia-border) !important;
    border-radius: 16px;
    box-shadow: 0 2px 12px var(--ia-shadow);
}
.cluster-title {
    font-size: 1.14rem;
    font-weight: 750;
    color: var(--ia-text-strong) !important;
    line-height: 1.45;
    margin-bottom: 0.6rem;
}
.badge {
    display: inline-block;
    padding: 0.2rem 0.58rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 650;
    margin: 0 0.32rem 0.35rem 0;
    white-space: nowrap;
    border: 1px solid transparent;
    line-height: 1.45;
}
.badge-local {
    background: var(--ia-badge-local-bg);
    color: var(--ia-badge-local-text);
    border-color: var(--ia-badge-local-border);
}
.badge-global {
    background: var(--ia-badge-global-bg);
    color: var(--ia-badge-global-text);
    border-color: var(--ia-badge-global-border);
}
.badge-mixed {
    background: var(--ia-badge-mixed-bg);
    color: var(--ia-badge-mixed-text);
    border-color: var(--ia-badge-mixed-border);
}
.badge-cat {
    background: var(--ia-badge-cat-bg);
    color: var(--ia-badge-cat-text);
    border-color: var(--ia-badge-cat-border);
}
.badge-count {
    background: var(--ia-badge-count-bg);
    color: var(--ia-badge-count-text);
    border-color: var(--ia-badge-count-border);
}
.score-box {
    background: linear-gradient(160deg, #1E3A8A, #2563EB);
    color: #FFFFFF;
    border-radius: 14px;
    padding: 0.75rem 0.55rem;
    text-align: center;
    box-shadow: 0 6px 18px rgba(37, 99, 235, 0.22);
}
.score-box .score-num {
    font-size: 1.5rem;
    font-weight: 800;
    line-height: 1.1;
    color: #FFFFFF;
}
.score-box .score-label {
    font-size: 0.66rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #DBEAFE;
    margin-top: 0.15rem;
}
.section-label {
    font-size: 0.74rem;
    font-weight: 750;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--ia-muted) !important;
    margin-bottom: 0.35rem;
}
.perspective {
    background: var(--ia-surface-soft);
    border-left: 3px solid var(--ia-primary);
    border-radius: 0 10px 10px 0;
    padding: 0.72rem 0.9rem;
    color: var(--ia-text) !important;
    font-size: 0.92rem;
    line-height: 1.62;
    margin: 0.15rem 0 0.95rem 0;
}
.ref-item {
    font-size: 0.86rem;
    line-height: 1.55;
    margin-bottom: 0.42rem;
    color: var(--ia-text);
}
.ref-item a {
    color: var(--ia-link) !important;
    text-decoration: none;
    font-weight: 550;
}
.ref-item a:hover {
    text-decoration: underline;
}
.ref-index {
    color: var(--ia-muted);
    margin-right: 0.25rem;
    font-weight: 600;
}
.ref-source {
    color: var(--ia-muted) !important;
    font-size: 0.78rem;
}
.meta-line {
    font-size: 0.81rem;
    color: var(--ia-muted) !important;
    line-height: 1.6;
}
.meta-line b {
    color: var(--ia-text-soft);
}
.article-row {
    font-size: 0.87rem;
    line-height: 1.6;
    padding: 0.42rem 0;
    border-bottom: 1px dashed var(--ia-border);
    color: var(--ia-text) !important;
}
.article-row:last-child {
    border-bottom: none;
}
.article-row a {
    color: var(--ia-link) !important;
    text-decoration: none;
    font-weight: 550;
}
.article-row a:hover {
    text-decoration: underline;
}
.article-num {
    display: inline-block;
    min-width: 1.5rem;
    color: var(--ia-muted) !important;
    font-weight: 700;
}
.article-meta {
    color: var(--ia-muted) !important;
    font-size: 0.78rem;
    margin-left: 0.3rem;
}

/* Onboarding */
.onboarding-card {
    background: var(--ia-surface);
    border: 1px solid var(--ia-border);
    border-radius: 14px;
    padding: 1.1rem 1.2rem;
    height: 100%;
    box-shadow: 0 2px 10px var(--ia-shadow);
}
.onboarding-card .step-num {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 1.8rem;
    height: 1.8rem;
    border-radius: 999px;
    background: var(--ia-step-bg);
    color: var(--ia-step-text);
    font-weight: 800;
    font-size: 0.85rem;
    margin-bottom: 0.65rem;
}
.onboarding-card h3 {
    font-size: 0.98rem;
    margin: 0 0 0.35rem 0;
    color: var(--ia-text-strong) !important;
}
.onboarding-card p {
    font-size: 0.88rem;
    color: var(--ia-text-soft) !important;
    margin: 0;
    line-height: 1.55;
}

/* Metric */
div[data-testid="stMetric"] {
    background: var(--ia-surface);
    border: 1px solid var(--ia-border);
    border-radius: 14px;
    padding: 0.8rem 1rem;
    box-shadow: 0 2px 10px var(--ia-shadow);
}
div[data-testid="stMetric"] [data-testid="stMetricLabel"],
div[data-testid="stMetric"] [data-testid="stMetricLabel"] * {
    color: var(--ia-muted) !important;
}
div[data-testid="stMetric"] [data-testid="stMetricValue"],
div[data-testid="stMetric"] [data-testid="stMetricValue"] * {
    color: var(--ia-text-strong) !important;
}

/* Tombol */
div.stButton button,
div.stDownloadButton button {
    border-radius: 10px;
    font-weight: 650;
    min-height: 2.65rem;
    border: 1px solid var(--ia-btn-border) !important;
    background-color: var(--ia-btn-bg) !important;
    color: var(--ia-btn-text) !important;
    transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}
div.stButton button p,
div.stDownloadButton button p {
    color: inherit !important;
}
div.stButton button:hover,
div.stDownloadButton button:hover {
    border-color: var(--ia-btn-hover-border) !important;
    color: var(--ia-link) !important;
}
div.stButton button[kind="primary"],
div.stButton button[data-testid="stBaseButton-primary"],
div.stDownloadButton button[kind="primary"],
div.stDownloadButton button[data-testid="stBaseButton-primary"] {
    background-color: var(--ia-primary) !important;
    border-color: var(--ia-primary) !important;
    color: #FFFFFF !important;
}
div.stButton button[kind="primary"] p,
div.stButton button[data-testid="stBaseButton-primary"] p,
div.stDownloadButton button[kind="primary"] p,
div.stDownloadButton button[data-testid="stBaseButton-primary"] p {
    color: #FFFFFF !important;
}
div.stButton button[kind="primary"]:hover,
div.stButton button[data-testid="stBaseButton-primary"]:hover,
div.stDownloadButton button[kind="primary"]:hover,
div.stDownloadButton button[data-testid="stBaseButton-primary"]:hover {
    background-color: var(--ia-primary-hover) !important;
    border-color: var(--ia-primary-hover) !important;
    color: #FFFFFF !important;
}
div.stButton button:disabled,
div.stDownloadButton button:disabled {
    opacity: 0.55;
    cursor: not-allowed;
}

/* Input & select */
div[data-baseweb="input"],
div[data-baseweb="base-input"],
div[data-baseweb="textarea"],
div[data-baseweb="base-textarea"] {
    background-color: var(--ia-input-bg) !important;
    color: var(--ia-text) !important;
}
div[data-baseweb="input"],
div[data-baseweb="textarea"] {
    border: 1px solid var(--ia-input-border) !important;
    border-radius: 8px !important;
}
div[data-baseweb="base-input"],
div[data-baseweb="base-textarea"] {
    border-color: transparent !important;
}
div[data-baseweb="input"] input,
div[data-baseweb="textarea"] textarea {
    color: var(--ia-text) !important;
    -webkit-text-fill-color: var(--ia-text) !important;
    background-color: transparent !important;
}
div[data-baseweb="input"] input::placeholder,
div[data-baseweb="textarea"] textarea::placeholder {
    color: var(--ia-muted) !important;
    -webkit-text-fill-color: var(--ia-muted) !important;
}
div[data-baseweb="select"] > div {
    background-color: var(--ia-input-bg) !important;
    border-color: var(--ia-input-border) !important;
    color: var(--ia-text) !important;
    border-radius: 8px !important;
}
div[data-baseweb="select"] input {
    color: var(--ia-text) !important;
    -webkit-text-fill-color: var(--ia-text) !important;
}
[data-testid="stMultiSelect"] [data-baseweb="select"] div:has(> input) + div {
    color: var(--ia-muted) !important;
}
div[data-baseweb="select"] [data-baseweb="tag"] {
    background-color: var(--ia-tag-bg) !important;
    color: var(--ia-tag-text) !important;
    border-radius: 6px !important;
}
div[data-baseweb="select"] [data-baseweb="tag"] span,
div[data-baseweb="select"] [data-baseweb="tag"] svg {
    color: var(--ia-tag-text) !important;
    fill: var(--ia-tag-text) !important;
}
div[data-baseweb="select"] > div svg {
    fill: var(--ia-text-soft) !important;
}
div[data-baseweb="popover"] {
    background-color: var(--ia-surface) !important;
    color: var(--ia-text) !important;
    border: 1px solid var(--ia-border) !important;
    border-radius: 10px !important;
    box-shadow: 0 10px 28px var(--ia-shadow) !important;
}
div[data-baseweb="popover"] > div,
div[data-baseweb="popover"] [data-no-focus-lock="true"],
div[data-baseweb="popover"] ul,
div[data-baseweb="popover"] ul > div,
div[data-baseweb="popover"] [role="listbox"] {
    background-color: var(--ia-surface) !important;
    color: var(--ia-text) !important;
}
div[data-baseweb="popover"] ul[data-testid="stSelectboxVirtualDropdown"],
div[data-baseweb="popover"] ul[data-testid="stSelectboxVirtualDropdownEmpty"],
div[data-baseweb="popover"] [role="listbox"] {
    border: 1px solid var(--ia-border) !important;
    border-radius: 10px !important;
}
div[data-baseweb="popover"] [role="option"],
div[data-baseweb="popover"] [role="option"] *,
div[data-baseweb="popover"] [role="listbox"] [role="option"] {
    color: var(--ia-text) !important;
}
div[data-baseweb="popover"] [role="option"]:hover,
div[data-baseweb="popover"] [role="option"][aria-selected="true"],
div[data-baseweb="popover"] [role="listbox"] [role="option"]:hover {
    background-color: var(--ia-hover) !important;
}
div[data-baseweb="popover"] ul[data-testid="stSelectboxVirtualDropdownEmpty"] li {
    color: var(--ia-muted) !important;
}

/* Slider & toggle */
[data-testid="stSlider"] {
    color: var(--ia-text) !important;
}
[data-testid="stSlider"] div,
[data-testid="stSlider"] span {
    color: var(--ia-text) !important;
}
[data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] {
    background-color: var(--ia-primary) !important;
    border-color: #FFFFFF !important;
}
[data-testid="stCheckbox"] label[data-baseweb="checkbox"] > div:first-of-type {
    background-color: var(--ia-border-strong) !important;
}
[data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:checked) > div:first-of-type {
    background-color: var(--ia-primary) !important;
}
[data-testid="stCheckbox"] p,
[data-testid="stCheckbox"] label {
    color: var(--ia-text) !important;
}

/* Code & expander & alert */
[data-testid="stCode"] pre,
.stCode pre {
    background-color: var(--ia-code-bg) !important;
    border: 1px solid var(--ia-border) !important;
    border-radius: 10px !important;
}
[data-testid="stCode"] code,
.stCode code {
    color: var(--ia-code-text) !important;
    white-space: pre-wrap !important;
    word-break: break-word !important;
}
[data-testid="stExpander"] {
    border: none !important;
}
[data-testid="stExpander"] details {
    background: transparent !important;
    border: none !important;
}
[data-testid="stExpander"] summary {
    color: var(--ia-text-soft) !important;
    font-weight: 600;
}
[data-testid="stExpander"] summary:hover {
    color: var(--ia-link) !important;
}
[data-testid="stExpander"] summary svg {
    fill: var(--ia-text-soft) !important;
}
[data-testid="stAlert"] {
    background-color: var(--ia-alert-bg) !important;
    border: 1px solid var(--ia-alert-border) !important;
    border-radius: 10px !important;
    margin-top: 1rem !important;
}
[data-testid="stAlert"] * {
    color: var(--ia-alert-text) !important;
}
[data-testid="stSidebarCollapseButton"] svg,
[data-testid="stExpandSidebarButton"] svg,
[data-testid="stSidebarCollapsedControl"] svg,
[data-testid="stToolbar"] svg {
    color: var(--ia-text) !important;
    fill: var(--ia-text) !important;
}
"""


def _vars_block(values: dict[str, str]) -> str:
    lines = "\n".join(f"  {name}: {value};" for name, value in values.items())
    return f":root {{\n{lines}\n}}\n"


def build_theme_css(is_dark: bool) -> str:
    variables = DARK_VARS if is_dark else LIGHT_VARS
    return f"<style>{_vars_block(variables)}{BASE_CSS_BODY}</style>"


st.markdown(build_theme_css(IS_DARK_MODE), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Fungsi ter-cache (TTL 1 jam) agar tidak kena rate-limit Google News
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner=False, max_entries=128)
def load_category_cached(category: str, source_filter: str) -> list[dict[str, Any]]:
    return scraper_engine.fetch_category_articles(category, source_filter)


@st.cache_data(ttl=3600, show_spinner=False, max_entries=64)
def load_custom_topic_cached(topic: str, source_filter: str) -> list[dict[str, Any]]:
    return scraper_engine.fetch_custom_topic(topic, source_filter)


# ---------------------------------------------------------------------------
# Helper tampilan & logika
# ---------------------------------------------------------------------------
def source_mix(cluster: dict[str, Any]) -> tuple[str, str]:
    """Label jenis sumber klaster: (teks, kelas CSS badge)."""
    local_count = int(cluster.get("local_count") or 0)
    total = int(cluster.get("article_count") or 0)
    if local_count <= 0:
        return "Global", "badge-global"
    if local_count >= total:
        return "Lokal Indonesia", "badge-local"
    return "Lokal + Global", "badge-mixed"


def category_display(category: str, custom_topic: str = "") -> str:
    if category == CUSTOM_CATEGORY_KEY and custom_topic:
        return f"Topik Kustom: {custom_topic}"
    return get_category_label(category)


def run_research(
    selected_categories: list[str],
    custom_topic: str,
    source_filter: str,
    local_bonus: float,
    top_n: int,
    force_refresh: bool = False,
) -> dict[str, Any] | None:
    """Tarik artikel (cached), analisis klaster, dan kembalikan paket hasil riset."""
    custom_topic = " ".join(custom_topic.split()).strip()
    if not selected_categories and not custom_topic:
        st.warning("Pilih minimal satu kategori atau isi kolom Topik Kustom terlebih dahulu.")
        return None

    if force_refresh:
        st.cache_data.clear()

    jobs: list[tuple[str, Any]] = [(category, "category") for category in selected_categories]
    if custom_topic:
        jobs.append((custom_topic, "custom"))

    total_steps = len(jobs)
    progress = st.progress(0.0, text="Menyiapkan riset editorial...")
    articles_by_category: dict[str, list[dict[str, Any]]] = {}

    try:
        for step, (value, kind) in enumerate(jobs):
            if kind == "category":
                progress.progress(
                    step / total_steps,
                    text=f"Menarik data kategori {get_category_label(value)}...",
                )
                articles = load_category_cached(value, source_filter)
                articles_by_category[value] = articles
            else:
                progress.progress(
                    step / total_steps,
                    text=f"Menarik data topik kustom '{value}'...",
                )
                articles = load_custom_topic_cached(value, source_filter)
                articles_by_category[CUSTOM_CATEGORY_KEY] = articles

        progress.progress(1.0, text="Mengelompokkan topik dan menghitung skor tren...")
        all_clusters: list[dict[str, Any]] = []
        for category, articles in articles_by_category.items():
            all_clusters.extend(
                text_mining.analyze_articles(
                    articles,
                    top_n=top_n,
                    local_bonus=local_bonus,
                    threshold=text_mining.DEFAULT_SIMILARITY_THRESHOLD,
                )
            )
        all_clusters.sort(
            key=lambda item: (item["score"], item["article_count"], item["unique_sources"]),
            reverse=True,
        )
    finally:
        progress.empty()

    settings_signature = (
        tuple(selected_categories),
        custom_topic,
        source_filter,
        round(float(local_bonus), 2),
        int(top_n),
    )
    return {
        "clusters": all_clusters,
        "total_articles": sum(len(items) for items in articles_by_category.values()),
        "articles_by_category": {key: len(value) for key, value in articles_by_category.items()},
        "active_categories": list(articles_by_category.keys()),
        "custom_topic": custom_topic,
        "generated_at": datetime.now(),
        "settings_signature": settings_signature,
        "local_bonus": float(local_bonus),
        "top_n": int(top_n),
    }


def build_excel_bytes(
    clusters: list[dict[str, Any]],
    custom_topic: str,
    generated_at: datetime,
) -> bytes:
    """Susun kalender editorial sebagai file Excel (.xlsx) yang rapi."""
    rows: list[dict[str, Any]] = []
    for cluster in clusters:
        references = list(cluster.get("references", []))
        ref_urls = [ref.get("url", "") for ref in references[:3]]
        while len(ref_urls) < 3:
            ref_urls.append("")
        mix_label, _ = source_mix(cluster)
        category = cluster.get("category", "")
        rows.append(
            {
                "Kategori": category_display(category, custom_topic),
                "Judul Trending": cluster.get("title", ""),
                "Skor Tren": cluster.get("score", 0),
                "Jumlah Artikel Serupa": cluster.get("article_count", 0),
                "Sumber Unik": cluster.get("unique_sources", 0),
                "Jenis Sumber": mix_label,
                "Total Engagement": cluster.get("engagement", 0),
                "Sudut Pandang Solusi": get_perspective(category, custom_topic),
                "Kata Kunci Gambar Sampul": ", ".join(get_image_keywords(category, custom_topic)),
                "Media Peliput": ", ".join(cluster.get("source_names", [])),
                "Referensi 1": ref_urls[0],
                "Referensi 2": ref_urls[1],
                "Referensi 3": ref_urls[2],
                "Tanggal Riset": generated_at.strftime("%Y-%m-%d %H:%M"),
            }
        )

    columns = [
        "Kategori", "Judul Trending", "Skor Tren", "Jumlah Artikel Serupa",
        "Sumber Unik", "Jenis Sumber", "Total Engagement",
        "Sudut Pandang Solusi", "Kata Kunci Gambar Sampul",
        "Media Peliput", "Referensi 1", "Referensi 2", "Referensi 3",
        "Tanggal Riset",
    ]
    dataframe = pd.DataFrame(rows, columns=columns)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name="Kalender Editorial")
        worksheet = writer.sheets["Kalender Editorial"]

        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter

        header_fill = PatternFill("solid", fgColor="1E3A8A")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        thin_border = Border(bottom=Side(style="thin", color="E2E8F0"))
        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        worksheet.row_dimensions[1].height = 30

        widths = {
            "A": 24, "B": 48, "C": 11, "D": 14, "E": 12, "F": 16, "G": 14,
            "H": 62, "I": 38, "J": 30, "K": 42, "L": 42, "M": 42, "N": 19,
        }
        for column_index in range(1, len(columns) + 1):
            letter = get_column_letter(column_index)
            worksheet.column_dimensions[letter].width = widths.get(letter, 18)

        wrap_columns = {"B", "H", "I", "J", "K", "L", "M"}
        for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row, max_col=len(columns)):
            for cell in row:
                letter = get_column_letter(cell.column)
                cell.alignment = Alignment(
                    vertical="top",
                    wrap_text=letter in wrap_columns,
                    horizontal="center" if letter in {"C", "D", "E", "F", "G", "N"} else "left",
                )
                cell.border = thin_border
                if letter == "C":
                    cell.number_format = "0.00"
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions
        worksheet.sheet_view.showGridLines = False

    return output.getvalue()


def cluster_digest(cluster: dict[str, Any]) -> str:
    raw = f"{cluster.get('category', '')}|{cluster.get('title', '')}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()[:12]


def cluster_card_key(cluster: dict[str, Any]) -> str:
    return f"cluster_card_{cluster_digest(cluster)}"


def render_cluster_card(
    cluster: dict[str, Any],
    custom_topic: str,
) -> None:
    category = cluster.get("category", "")
    mix_label, mix_class = source_mix(cluster)
    cat_label = get_category_label(category)
    keywords_text = ", ".join(get_image_keywords(category, custom_topic))
    perspective = get_perspective(category, custom_topic)

    with st.container(border=True, key=cluster_card_key(cluster)):
        title_col, score_col = st.columns([6.2, 1.2], vertical_alignment="center")
        with title_col:
            st.markdown(
                f'<div class="cluster-title">{html.escape(cluster.get("title", ""))}</div>',
                unsafe_allow_html=True,
            )
            badges = [
                f'<span class="badge {mix_class}">{html.escape(mix_label)}</span>',
                f'<span class="badge badge-cat">Kategori: {html.escape(cat_label)}</span>',
                f'<span class="badge badge-count">{int(cluster.get("article_count", 0))} artikel</span>',
                f'<span class="badge badge-count">{int(cluster.get("unique_sources", 0))} media</span>',
            ]
            st.markdown("".join(badges), unsafe_allow_html=True)
        with score_col:
            st.markdown(
                f'<div class="score-box"><div class="score-num">{float(cluster.get("score", 0)):.1f}</div>'
                f'<div class="score-label">Skor Tren</div></div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            '<div class="section-label">Sudut Pandang Solusi</div>'
            f'<div class="perspective">{html.escape(perspective)}</div>',
            unsafe_allow_html=True,
        )

        kw_col, ref_col = st.columns([1, 1.35], gap="large")
        with kw_col:
            st.markdown(
                '<div class="section-label">Kata Kunci Gambar Sampul (Canva / Freepik / Pinterest)</div>',
                unsafe_allow_html=True,
            )
            st.code(keywords_text, language=None, wrap_lines=True)
        with ref_col:
            st.markdown(
                '<div class="section-label">Tautan Referensi Sumber</div>',
                unsafe_allow_html=True,
            )
            reference_parts: list[str] = []
            for number, ref in enumerate(cluster.get("references", []), start=1):
                url = html.escape(str(ref.get("url", "")), quote=True)
                title = html.escape(str(ref.get("title", "")))
                source = html.escape(str(ref.get("source", "")))
                reference_parts.append(
                    f'<div class="ref-item"><span class="ref-index">{number}.</span>'
                    f'<a href="{url}" target="_blank" rel="noopener noreferrer">{title}</a> '
                    f'<span class="ref-source">- {source}</span></div>'
                )
            if not reference_parts:
                reference_parts.append('<div class="ref-item">Belum ada tautan referensi.</div>')
            st.markdown("".join(reference_parts), unsafe_allow_html=True)

        source_names = cluster.get("source_names", [])
        media_text = ", ".join(source_names[:6]) + ("..." if len(source_names) > 6 else "")
        st.markdown(
            f'<div class="meta-line">Kategori: <b>{html.escape(category_display(category, custom_topic))}</b>'
            f' &nbsp;|&nbsp; Media: {html.escape(media_text)}'
            f' &nbsp;|&nbsp; Engagement: {int(cluster.get("engagement", 0))}'
            f' &nbsp;|&nbsp; Artikel lokal: {int(cluster.get("local_count", 0))}/{int(cluster.get("article_count", 0))}</div>',
            unsafe_allow_html=True,
        )

        with st.expander(
            f"Lihat {int(cluster.get('article_count', 0))} artikel sumber dan detail klaster"
        ):
            article_rows: list[str] = []
            for number, article in enumerate(cluster.get("articles", []), start=1):
                article_url = html.escape(str(article.get("url", "")), quote=True)
                article_title = html.escape(text_mining.display_title(article.get("title", "")))
                if article_url:
                    title_html = (
                        f'<a href="{article_url}" target="_blank" rel="noopener noreferrer">{article_title}</a>'
                    )
                else:
                    title_html = article_title
                meta_bits = [html.escape(str(article.get("source", "")))]
                published = str(article.get("published", ""))[:10]
                if published:
                    meta_bits.append(published)
                engagement = int(article.get("engagement") or 0)
                if engagement:
                    meta_bits.append(f"{engagement} interaksi")
                if article.get("is_local"):
                    meta_bits.append("Lokal")
                article_rows.append(
                    f'<div class="article-row"><span class="article-num">{number}.</span>{title_html} '
                    f'<span class="article-meta">{" | ".join(bit for bit in meta_bits if bit)}</span></div>'
                )
            st.markdown("".join(article_rows), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar kontrol
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## Panel Riset")
    st.caption("Editorial Research Dashboard")
    st.toggle(
        "Mode Gelap",
        key="dark_mode",
        help="Aktifkan tema gelap agar tampilan lebih nyaman dibaca di lingkungan minim cahaya.",
    )

    st.divider()
    st.markdown("### Pilih Kategori")
    select_col, clear_col = st.columns(2)
    with select_col:
        if st.button("Pilih Semua", key="select_all_categories", width="stretch"):
            st.session_state[CATEGORY_STATE_KEY] = list(CATEGORY_ORDER)
    with clear_col:
        if st.button("Kosongkan", key="clear_categories", width="stretch"):
            st.session_state[CATEGORY_STATE_KEY] = []

    selected_categories = st.multiselect(
        "Kategori",
        options=CATEGORY_ORDER,
        format_func=lambda key: CATEGORY_LABELS.get(key, key),
        key=CATEGORY_STATE_KEY,
        placeholder="Belum ada kategori dipilih",
    )
    if selected_categories:
        st.caption(f"{len(selected_categories)} dari 11 kategori dipilih.")
    else:
        st.caption("Pilih satu atau beberapa kategori, atau gunakan Topik Kustom di bawah.")

    st.markdown("### Topik Kustom")
    custom_topic = st.text_input(
        "Topik spesifik (opsional)",
        key="custom_topic_input",
        placeholder="mis. fintech syariah, keamanan data",
        help=(
            "Kosongkan bila cukup memilih kategori di atas. Topik ini dicari melalui "
            "Dynamic Google News RSS Query (when:7d) untuk berita Indonesia dan global."
        ),
    )

    st.divider()
    st.markdown("### Filter dan Bobot")
    source_label = st.selectbox(
        "Filter Bahasa / Sumber",
        options=list(SOURCE_FILTERS.keys()),
        index=0,
        key="source_filter_label",
    )
    source_filter = SOURCE_FILTERS[source_label]

    local_bonus = st.slider(
        "Prioritas Berita Lokal Indonesia",
        min_value=0.0,
        max_value=5.0,
        value=2.5,
        step=0.1,
        key="local_bonus_slider",
        help="Bonus Lokal yang ditambahkan pada Skor Tren untuk klaster yang memuat sumber berita Indonesia.",
    )
    top_n = st.slider(
        "Jumlah Topik per Kategori",
        min_value=3,
        max_value=10,
        value=5,
        step=1,
        key="top_n_slider",
    )
    st.divider()
    run_clicked = st.button("Jalankan Riset", type="primary", key="run_research_btn", width="stretch")
    refresh_clicked = st.button(
        "Paksa Refresh Data Terbaru",
        key="force_refresh_btn",
        width="stretch",
        help="Menghapus cache 1 jam dan menarik ulang seluruh data langsung dari internet.",
    )
    st.caption(
        "Data di-cache 1 jam. Gunakan Paksa Refresh Data Terbaru untuk menarik ulang data dari internet."
    )

# ---------------------------------------------------------------------------
# Aksi tombol
# ---------------------------------------------------------------------------
if run_clicked or refresh_clicked:
    result = run_research(
        selected_categories=selected_categories,
        custom_topic=custom_topic,
        source_filter=source_filter,
        local_bonus=local_bonus,
        top_n=top_n,
        force_refresh=refresh_clicked,
    )
    if result is not None:
        st.session_state["research_result"] = result
        if refresh_clicked:
            st.toast("Cache dibersihkan dan data terbaru berhasil ditarik.")
        else:
            st.toast("Riset editorial selesai dijalankan.")

# ---------------------------------------------------------------------------
# Area utama
# ---------------------------------------------------------------------------
result: dict[str, Any] | None = st.session_state.get("research_result")

hero_warning = ""
if result is not None:
    hero_warning = (
        '<div class="ia-hero-warning" role="alert">'
        '<b>Peringatan:</b> Judul yang disarankan merupakan judul artikel milik media lain. '
        'Gunakan hanya sebagai referensi riset, lalu kembangkan dengan sudut pandang dan '
        'gaya penulisan sendiri. Jangan menyalin judul atau isi artikel secara mentah.'
        '</div>'
    )

st.markdown(
    '<div class="ia-hero">'
    '<div class="ia-kicker">Editorial Research Dashboard</div>'
    '<h1>Trending Topic &amp; Editorial Research Finder</h1>'
    f'{hero_warning}'
    '<p>Temukan topik teknologi dan bisnis digital yang sedang trending 7 hari terakhir, '
    'lengkapi dengan skor tren, referensi sumber, sudut pandang solusi, dan saran '
    'kata kunci gambar sampul yang siap diekspor ke kalender editorial.</p>'
    '</div>',
    unsafe_allow_html=True,
)

if result is None:
    st.markdown("### Mulai Riset Editorial")
    st.caption("Atur pilihan di sidebar, lalu klik tombol Jalankan Riset.")
    col_a, col_b, col_c = st.columns(3, gap="medium")
    with col_a:
        st.markdown(
            '<div class="onboarding-card"><div class="step-num">1</div>'
            '<h3>Pilih Kategori atau Topik</h3>'
            '<p>Centang satu atau beberapa dari 11 kategori tersedia, atau ketik topik kustom '
            'untuk pencarian Google News RSS dinamis.</p></div>',
            unsafe_allow_html=True,
        )
    with col_b:
        st.markdown(
            '<div class="onboarding-card"><div class="step-num">2</div>'
            '<h3>Atur Prioritas Lokal</h3>'
            '<p>Gunakan slider Bonus Lokal (default 2,5) agar berita Indonesia dapat bersaing '
            'dengan artikel global yang memiliki metrik interaksi Dev.to dan Hacker News.</p></div>',
            unsafe_allow_html=True,
        )
    with col_c:
        st.markdown(
            '<div class="onboarding-card"><div class="step-num">3</div>'
            '<h3>Tinjau dan Ekspor</h3>'
            '<p>Tinjau brief setiap topik, lalu unduh kalender editorial dalam format '
            'Excel (.xlsx) untuk koordinasi tim konten.</p></div>',
            unsafe_allow_html=True,
        )
    st.info(
        "Tips: pilih kategori Artificial Intelligence atau Web Development terlebih dahulu "
        "untuk riset cepat, lalu tambahkan kategori lain sesuai kebutuhan."
    )
else:
    clusters_all: list[dict[str, Any]] = result.get("clusters", [])
    result_custom_topic: str = result.get("custom_topic", "")

    header_col, download_col = st.columns([3.2, 1.3], vertical_alignment="center")
    with header_col:
        st.markdown("### Hasil Riset Editorial")
        st.caption(
            f"Terakhir dibuat: {result['generated_at'].strftime('%d/%m/%Y %H:%M')} | "
            f"Bonus Lokal {result.get('local_bonus', 2.5):.1f} | "
            f"Maks. {result.get('top_n', 5)} topik per kategori"
        )
    with download_col:
        if clusters_all:
            excel_bytes = build_excel_bytes(
                clusters_all,
                result_custom_topic,
                result["generated_at"],
            )
            st.download_button(
                "Download Excel (.xlsx)",
                data=excel_bytes,
                file_name=f"trending_topic_kalender_editorial_{result['generated_at'].strftime('%Y%m%d_%H%M')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="download_excel_btn",
                type="primary",
                width="stretch",
            )
        else:
            st.button(
                "Download Excel (.xlsx)",
                disabled=True,
                key="download_excel_disabled",
                width="stretch",
            )

    current_signature = (
        tuple(selected_categories),
        " ".join(custom_topic.split()).strip(),
        source_filter,
        round(float(local_bonus), 2),
        int(top_n),
    )
    if result.get("settings_signature") != current_signature:
        st.info(
            "Pengaturan di sidebar sudah berubah. Klik tombol Jalankan Riset untuk memperbarui hasil."
        )

    metric_cols = st.columns(3, gap="medium")
    metric_cols[0].metric("Total Artikel Ditarik", f"{int(result.get('total_articles', 0)):,}")
    metric_cols[1].metric("Jumlah Klaster Trending", f"{len(clusters_all):,}")
    metric_cols[2].metric("Kategori Aktif", f"{len(result.get('active_categories', [])):,}")

    if not result.get("active_categories"):
        st.warning("Tidak ada kategori yang diproses.")
    elif not clusters_all:
        st.warning(
            "Tidak ada artikel yang berhasil ditarik untuk pilihan ini. Coba longgarkan filter sumber, "
            "ganti kata kunci topik kustom, atau klik Paksa Refresh Data Terbaru."
        )
    else:
        st.caption(
            f"Menampilkan {len(clusters_all)} topik teratas, diurutkan berdasarkan Skor Tren "
            "(jumlah sumber unik, jumlah artikel serupa, engagement, dan Bonus Lokal)."
        )
        for cluster in clusters_all:
            render_cluster_card(cluster, result_custom_topic)
