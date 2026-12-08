import html
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import quote, urlparse
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


st.set_page_config(
    page_title="FinePrint | Clause Risk Scanner",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="collapsed",
)


THEME_CSS = """
<style>
:root {
    --bg: #070b16;
    --surface: rgba(15, 23, 42, 0.72);
    --surface-strong: rgba(20, 30, 55, 0.92);
    --border: rgba(148, 163, 184, 0.18);
    --text: #f8fafc;
    --muted: #9fb0c7;
    --cyan: #22d3ee;
    --violet: #8b5cf6;
    --blue: #3b82f6;
    --green: #22c55e;
    --amber: #f59e0b;
    --orange: #f97316;
    --red: #fb7185;
}

html, body, [class*="css"] {
    font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
        "Segoe UI", sans-serif;
}

.stApp {
    color: var(--text);
    background:
        radial-gradient(circle at 12% 18%, rgba(34, 211, 238, 0.10), transparent 27%),
        radial-gradient(circle at 88% 12%, rgba(139, 92, 246, 0.13), transparent 30%),
        linear-gradient(145deg, #050813 0%, #091121 48%, #070b16 100%);
    min-height: 100vh;
    overflow-x: hidden;
}

.stApp::before,
.stApp::after {
    content: "";
    position: fixed;
    width: 34rem;
    height: 34rem;
    border-radius: 50%;
    filter: blur(85px);
    opacity: 0.22;
    pointer-events: none;
    z-index: 0;
}

.stApp::before {
    top: -13rem;
    left: -10rem;
    background: linear-gradient(135deg, var(--cyan), var(--blue));
    animation: orbFloatOne 15s ease-in-out infinite alternate;
}

.stApp::after {
    right: -11rem;
    bottom: -15rem;
    background: linear-gradient(135deg, var(--violet), #ec4899);
    animation: orbFloatTwo 18s ease-in-out infinite alternate;
}

@keyframes orbFloatOne {
    0% { transform: translate3d(0, 0, 0) scale(1); }
    100% { transform: translate3d(11rem, 8rem, 0) scale(1.16); }
}

@keyframes orbFloatTwo {
    0% { transform: translate3d(0, 0, 0) scale(1.08); }
    100% { transform: translate3d(-12rem, -7rem, 0) scale(0.92); }
}

@keyframes shimmer {
    0% { transform: translateX(-130%); }
    100% { transform: translateX(160%); }
}

@keyframes pulseDot {
    0%, 100% { box-shadow: 0 0 0 0 rgba(34, 211, 238, 0.35); }
    50% { box-shadow: 0 0 0 8px rgba(34, 211, 238, 0); }
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stToolbar"],
#MainMenu,
footer {
    visibility: hidden;
}

.main .block-container {
    position: relative;
    z-index: 1;
    max-width: 1180px;
    padding-top: 2.2rem;
    padding-bottom: 4rem;
}

.hero-card {
    position: relative;
    overflow: hidden;
    padding: 2.2rem 2.35rem;
    margin-bottom: 1.35rem;
    border: 1px solid var(--border);
    border-radius: 24px;
    background: linear-gradient(
        135deg,
        rgba(15, 23, 42, 0.90),
        rgba(21, 30, 56, 0.68)
    );
    backdrop-filter: blur(22px);
    -webkit-backdrop-filter: blur(22px);
    box-shadow: 0 24px 80px rgba(0, 0, 0, 0.34);
}

.hero-card::after {
    content: "";
    position: absolute;
    top: -70%;
    left: -30%;
    width: 40%;
    height: 230%;
    transform: rotate(22deg);
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.08), transparent);
    animation: shimmer 9s ease-in-out infinite;
    pointer-events: none;
}

.brand-row {
    display: flex;
    align-items: center;
    gap: 0.85rem;
    margin-bottom: 0.75rem;
}

.brand-icon {
    display: grid;
    place-items: center;
    width: 54px;
    height: 54px;
    border-radius: 16px;
    font-size: 1.8rem;
    background: linear-gradient(135deg, rgba(34,211,238,.24), rgba(139,92,246,.30));
    border: 1px solid rgba(103, 232, 249, 0.28);
    box-shadow: 0 12px 30px rgba(34, 211, 238, 0.12);
}

.brand-title {
    margin: 0;
    font-size: clamp(2.25rem, 6vw, 4.2rem);
    line-height: 0.95;
    letter-spacing: -0.055em;
    font-weight: 850;
    color: #ffffff;
}

.gradient-text {
    background: linear-gradient(90deg, #67e8f9, #a78bfa 52%, #f0abfc);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}

.hero-copy {
    max-width: 800px;
    margin: 0.8rem 0 1.15rem;
    color: #c9d5e7;
    font-size: 1.08rem;
    line-height: 1.7;
}

.tag-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.6rem;
}

.tag {
    display: inline-flex;
    align-items: center;
    gap: 0.42rem;
    padding: 0.44rem 0.72rem;
    border-radius: 999px;
    color: #dbeafe;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    background: rgba(30, 41, 59, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.18);
}

.live-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--cyan);
    animation: pulseDot 2s infinite;
}

.panel {
    padding: 1.35rem 1.45rem 1.1rem;
    margin: 1rem 0;
    border: 1px solid var(--border);
    border-radius: 20px;
    background: var(--surface);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    box-shadow: 0 18px 54px rgba(0, 0, 0, 0.22);
}

.section-kicker {
    margin-bottom: 0.2rem;
    color: var(--cyan);
    font-size: 0.74rem;
    font-weight: 800;
    letter-spacing: 0.16em;
    text-transform: uppercase;
}

.section-title {
    margin: 0 0 0.35rem;
    color: #f8fafc;
    font-size: 1.45rem;
    font-weight: 800;
}

.section-copy {
    margin: 0 0 0.75rem;
    color: var(--muted);
}

.stTextArea textarea {
    min-height: 230px;
    color: #edf5ff !important;
    caret-color: var(--cyan);
    background: rgba(5, 10, 24, 0.82) !important;
    border: 1px solid rgba(103, 232, 249, 0.18) !important;
    border-radius: 16px !important;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.025);
    transition: border-color .2s ease, box-shadow .2s ease, transform .2s ease;
}

.stTextArea textarea:focus {
    border-color: rgba(34, 211, 238, 0.74) !important;
    box-shadow: 0 0 0 4px rgba(34, 211, 238, 0.10) !important;
}

.stTextArea textarea::placeholder {
    color: #60728c !important;
}

.stTextInput input {
    color: #edf5ff !important;
    caret-color: var(--cyan);
    background: rgba(5, 10, 24, 0.82) !important;
    border: 1px solid rgba(103, 232, 249, 0.18) !important;
    border-radius: 12px !important;
}

.stTextInput input:focus {
    border-color: rgba(34, 211, 238, 0.74) !important;
    box-shadow: 0 0 0 4px rgba(34, 211, 238, 0.10) !important;
}

[data-testid="stExpander"] {
    margin: 0.65rem 0 1.2rem;
    border: 1px solid var(--border) !important;
    border-radius: 16px !important;
    background: rgba(15, 23, 42, 0.62) !important;
}

[data-testid="stExpander"] details,
[data-testid="stExpander"] summary {
    color: #f8fafc !important;
    background: rgba(15, 23, 42, 0.88) !important;
}

[data-testid="stExpander"] summary:hover {
    background: rgba(30, 41, 59, 0.96) !important;
}

[data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary span,
[data-testid="stExpander"] summary svg {
    color: #f8fafc !important;
    fill: #f8fafc !important;
}

[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
[data-testid="stTextInput"] label,
[data-testid="stTextInput"] label p,
[data-testid="stTextArea"] label,
[data-testid="stTextArea"] label p,
[data-testid="stSelectbox"] label,
[data-testid="stSelectbox"] label p {
    color: #e2e8f0 !important;
}

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
    color: #dbeafe !important;
}

[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p {
    color: #cbd5e1 !important;
}

[data-testid="stMetricValue"],
[data-testid="stMetricValue"] div {
    color: #ffffff !important;
}

.stButton > button,
.stDownloadButton > button {
    width: 100%;
    min-height: 3.05rem;
    border: 0 !important;
    border-radius: 14px !important;
    color: #ffffff !important;
    font-weight: 800 !important;
    letter-spacing: 0.01em;
    background: linear-gradient(100deg, #0891b2, #4f46e5 52%, #7c3aed) !important;
    box-shadow: 0 12px 30px rgba(79, 70, 229, 0.28);
    transition: transform .2s ease, box-shadow .2s ease, filter .2s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    transform: translateY(-2px);
    filter: brightness(1.12);
    box-shadow: 0 17px 38px rgba(79, 70, 229, 0.38);
}

.metric-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.9rem;
    margin: 1.15rem 0 1.35rem;
}

.metric-card {
    position: relative;
    overflow: hidden;
    padding: 1.15rem 1.2rem;
    border-radius: 17px;
    background: linear-gradient(145deg, rgba(22,32,58,.92), rgba(12,20,39,.82));
    border: 1px solid var(--border);
    box-shadow: 0 14px 38px rgba(0,0,0,.20);
    transition: transform .2s ease, border-color .2s ease;
}

.metric-card:hover {
    transform: translateY(-4px);
    border-color: rgba(103, 232, 249, 0.34);
}

.metric-label {
    color: var(--muted);
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}

.metric-value {
    margin-top: 0.18rem;
    color: #ffffff;
    font-size: 2.25rem;
    line-height: 1;
    font-weight: 850;
}

.metric-card.cyan { border-top: 3px solid var(--cyan); }
.metric-card.rose { border-top: 3px solid var(--red); }
.metric-card.green { border-top: 3px solid var(--green); }

.table-shell {
    overflow-x: auto;
    margin: 0.65rem 0 1.4rem;
    border: 1px solid var(--border);
    border-radius: 17px;
    background: rgba(7, 13, 27, 0.76);
    box-shadow: 0 16px 44px rgba(0,0,0,.20);
}

.result-table {
    width: 100%;
    min-width: 980px;
    border-collapse: collapse;
}

.result-table th {
    padding: 0.92rem 0.9rem;
    color: #a5f3fc;
    background: rgba(30, 41, 59, 0.92);
    border-bottom: 1px solid var(--border);
    font-size: 0.72rem;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    text-align: left;
}

.result-table td {
    padding: 0.86rem 0.9rem;
    color: #dce7f6;
    border-bottom: 1px solid rgba(148, 163, 184, 0.10);
    vertical-align: top;
}

.result-table tr:last-child td { border-bottom: 0; }
.result-table tbody tr { transition: background .18s ease; }
.result-table tbody tr:hover { background: rgba(34, 211, 238, 0.055); }
.result-table .clause-cell { min-width: 360px; line-height: 1.5; }

.verdict-chip,
.priority-chip {
    display: inline-flex;
    align-items: center;
    padding: 0.3rem 0.55rem;
    border-radius: 999px;
    font-size: 0.69rem;
    font-weight: 800;
    white-space: nowrap;
}

.verdict-fair { color: #86efac; background: rgba(34,197,94,.12); }
.verdict-unfair { color: #fda4af; background: rgba(244,63,94,.13); }
.priority-none { color: #86efac; background: rgba(34,197,94,.10); }
.priority-low { color: #fcd34d; background: rgba(245,158,11,.12); }
.priority-medium { color: #fdba74; background: rgba(249,115,22,.13); }
.priority-high { color: #fda4af; background: rgba(244,63,94,.14); }

.clause-card {
    position: relative;
    overflow: hidden;
    padding: 1.1rem 1.2rem 1.05rem;
    margin: 0 0 0.85rem;
    border: 1px solid var(--border);
    border-left: 4px solid var(--accent);
    border-radius: 16px;
    background: linear-gradient(135deg, var(--card-bg), rgba(12,20,38,.78));
    box-shadow: 0 12px 34px rgba(0,0,0,.18);
    transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease;
}

.clause-card:hover {
    transform: translateX(5px);
    box-shadow: 0 17px 42px rgba(0,0,0,.28);
}

.clause-card.priority-none { --accent: #22c55e; --card-bg: rgba(34,197,94,.09); }
.clause-card.priority-low { --accent: #f59e0b; --card-bg: rgba(245,158,11,.09); }
.clause-card.priority-medium { --accent: #f97316; --card-bg: rgba(249,115,22,.10); }
.clause-card.priority-high { --accent: #fb7185; --card-bg: rgba(244,63,94,.11); }

.clause-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    margin-bottom: 0.7rem;
}

.clause-number {
    color: #ffffff;
    font-size: 0.94rem;
    font-weight: 800;
}

.clause-copy {
    margin-bottom: 0.72rem;
    color: #e5edf8;
    font-size: 1rem;
    line-height: 1.62;
}

.clause-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 0.55rem;
    color: var(--muted);
    font-size: 0.78rem;
}

.meta-pill {
    padding: 0.32rem 0.55rem;
    border-radius: 8px;
    background: rgba(15, 23, 42, 0.70);
    border: 1px solid rgba(148,163,184,.12);
}

.empty-card,
.error-card {
    padding: 1rem 1.1rem;
    border-radius: 14px;
    color: #dbeafe;
    background: rgba(30, 41, 59, 0.72);
    border: 1px solid var(--border);
}

.error-card {
    color: #fecdd3;
    background: rgba(127, 29, 29, 0.28);
    border-color: rgba(251, 113, 133, 0.30);
}

@media (max-width: 760px) {
    .main .block-container { padding: 1.1rem 0.85rem 3rem; }
    .hero-card { padding: 1.45rem 1.2rem; border-radius: 19px; }
    .brand-icon { width: 46px; height: 46px; }
    .metric-grid { grid-template-columns: 1fr; }
    .hero-copy { font-size: 0.98rem; }
    .clause-head { align-items: flex-start; flex-direction: column; gap: .55rem; }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        scroll-behavior: auto !important;
    }
}
</style>
"""

def render_html(content, **_ignored_options):
    """Render trusted application HTML without Markdown indentation rules."""
    st.html(content)


render_html(THEME_CSS)


@st.cache_resource(show_spinner="Loading the FinePrint analysis engine...")
def load_pipeline():
    pipeline_path = Path(__file__).with_name(
        "fineprint_pipeline_bundle.joblib"
    )
    if not pipeline_path.exists():
        raise FileNotFoundError(
            "fineprint_pipeline_bundle.joblib must be stored beside app.py"
        )
    return joblib.load(pipeline_path)


try:
    PIPELINE = load_pipeline()
except Exception as error:
    render_html(
        f'<div class="error-card"><strong>Model loading failed:</strong> '
        f'{html.escape(str(error))}</div>',
        unsafe_allow_html=True,
    )
    st.stop()


BINARY = PIPELINE["binary_bundle"]
MULTILABEL = PIPELINE["multilabel_bundle"]
LABEL_NAMES = MULTILABEL["label_names"]
INTEGRATION_RULE = PIPELINE["integration_rule"]
PRIORITY = PIPELINE["review_priority_thresholds"]


def normalize_text(text):
    text = unicodedata.normalize("NFKC", str(text)).replace("\u00A0", " ")
    return re.sub(r"\s+", " ", text).strip()


def split_document(text):
    blocks = re.split(r"\n+|(?<=[.!?])\s+", str(text))
    clauses = []
    for block in blocks:
        normalized = normalize_text(block)
        if len(normalized.split()) >= 4:
            clauses.append(normalized)
    return clauses


def analyze_document(text):
    clauses = split_document(text)
    if not clauses:
        raise ValueError(
            "Enter at least one complete clause containing four or more words."
        )

    binary_features = BINARY["vectorizer"].transform(clauses)
    unfair_probabilities = BINARY["model"].predict_proba(binary_features)[:, 1]
    binary_predictions = (
        unfair_probabilities >= BINARY["threshold"]
    ).astype(int)

    category_features = MULTILABEL["vectorizer"].transform(clauses)
    category_probabilities = MULTILABEL["model"].predict_proba(
        category_features
    )
    category_predictions = (
        category_probabilities >= MULTILABEL["thresholds"]
    ).astype(int)
    any_category = (category_predictions.sum(axis=1) > 0).astype(int)

    if INTEGRATION_RULE == "Binary Only":
        final_predictions = binary_predictions
    elif INTEGRATION_RULE == "Categories Only":
        final_predictions = any_category
    else:
        final_predictions = np.logical_or(
            binary_predictions,
            any_category,
        ).astype(int)

    rows = []
    for index, clause in enumerate(clauses):
        category_ids = np.where(category_predictions[index] == 1)[0].tolist()
        categories = [LABEL_NAMES[int(label_id)] for label_id in category_ids]
        category_scores = [
            float(category_probabilities[index, label_id])
            for label_id in category_ids
        ]

        is_unfair = bool(final_predictions[index])
        unfair_probability = float(unfair_probabilities[index])
        confidence = (
            max([unfair_probability] + category_scores)
            if is_unfair
            else 1.0 - unfair_probability
        )

        if not is_unfair:
            review_priority = "NONE"
        elif confidence >= PRIORITY["high"]:
            review_priority = "HIGH"
        elif confidence >= PRIORITY["medium"]:
            review_priority = "MEDIUM"
        else:
            review_priority = "LOW"

        rows.append(
            {
                "Clause Number": index + 1,
                "Clause": clause,
                "Verdict": "POTENTIALLY UNFAIR" if is_unfair else "FAIR",
                "Unfair Probability": unfair_probability,
                "Confidence": confidence,
                "Review Priority": review_priority,
                "Detected Categories": (
                    " | ".join(categories) if categories else "None"
                ),
            }
        )

    return pd.DataFrame(rows)


def build_complaint_draft(row, reporting_information):
    """Create an editable evidence-based complaint draft."""
    company = str(
        reporting_information.get("website_name", "")
        or "the service provider"
    ).strip()
    official_email = str(
        reporting_information.get("official_email", "") or ""
    ).strip()
    terms_url = str(
        reporting_information.get("terms_url", "") or ""
    ).strip()
    contact_url = str(
        reporting_information.get("contact_url", "") or ""
    ).strip()

    clause = str(row["Clause"]).strip()
    categories = str(row["Detected Categories"]).strip()
    category_lower = categories.lower()

    recommendations = []

    if "termination" in category_lower:
        recommendations.append(
            "Please consider adding reasonable notice, a clear explanation, "
            "and an accessible appeal or review process."
        )

    if "change" in category_lower:
        recommendations.append(
            "Please consider providing advance notice, a clear explanation "
            "of material changes, and a reasonable opportunity for users "
            "to respond."
        )

    if "arbitration" in category_lower:
        recommendations.append(
            "Please clearly explain the dispute-resolution process and "
            "consider providing a reasonable opt-out or alternative "
            "review mechanism."
        )

    if "liability" in category_lower or "limitation" in category_lower:
        recommendations.append(
            "Please clarify the scope of this limitation and consider "
            "adding reasonable exceptions and available remedies."
        )

    if not recommendations:
        recommendations.append(
            "Please clarify this clause and consider revising it to provide "
            "users with clearer notice, reasons, safeguards, and review options."
        )

    requested_action = (
        "Requested review actions:\n"
        + "\n".join(
            f"- {recommendation}"
            for recommendation in recommendations
        )
    )

    lines = [
        "Subject: Request to review a potentially unfair Terms of Service clause",
    ]

    if official_email:
        lines.append(f"To: {official_email}")

    lines.extend(
        [
            "",
            f"Dear {company} Support or Legal Team,",
            "",
            (
                "I am requesting a review of the following clause from "
                "your Terms of Service:"
            ),
            "",
            f'“{clause}”',
            "",
            "FinePrint assessment evidence:",
            f"- Clause number: {int(row['Clause Number'])}",
            f"- Detected category: {categories}",
            (
                "- Potentially unfair probability: "
                f"{float(row['Unfair Probability']):.2%}"
            ),
            f"- Model confidence: {float(row['Confidence']):.2%}",
            f"- Review priority: {row['Review Priority']}",
            "",
            (
                "FinePrint identified this clause as potentially unfair and "
                "suitable for human review. This automated assessment is "
                "not a legal determination."
            ),
            "",
            requested_action,
        ]
    )

    if terms_url:
        lines.extend(["", f"Terms source: {terms_url}"])

    if contact_url:
        lines.append(f"Official contact page: {contact_url}")

    lines.extend(
        [
            "",
            (
                "Thank you for reviewing this request and clarifying how "
                "the clause protects users."
            ),
            "",
            "Sincerely,",
            "A concerned user",
        ]
    )

    return "\n".join(lines)


def is_valid_email(email_address):
    """Return True for a simple, well-formed email address."""
    email_address = str(email_address or "").strip()
    return bool(
        re.fullmatch(
            r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
            r"@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+",
            email_address,
        )
    )


def is_valid_http_url(url):
    """Allow only absolute HTTP or HTTPS contact URLs."""
    url = str(url or "").strip()
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return (
        parsed.scheme.lower() in {"http", "https"}
        and bool(parsed.netloc)
        and not any(character.isspace() for character in url)
    )


def is_placeholder_contact(value):
    """Detect reserved demonstration domains that cannot receive traffic."""
    value = str(value or "").strip().lower()
    if "@" in value and "://" not in value:
        hostname = value.rsplit("@", 1)[-1]
    else:
        try:
            hostname = urlparse(value).hostname or ""
        except ValueError:
            hostname = ""

    reserved_suffixes = (
        ".example",
        ".invalid",
        ".test",
        ".localhost",
    )
    return (
        hostname in {"example", "invalid", "test", "localhost"}
        or hostname.endswith(reserved_suffixes)
    )


def build_mailto_link(recipient, subject, body):
    """Create a user-approved prepared-email link."""
    return (
        f"mailto:{quote(str(recipient).strip(), safe='@.+-_')}"
        f"?subject={quote(str(subject), safe='')}"
        f"&body={quote(str(body), safe='')}"
    )


def build_gmail_compose_link(recipient, subject, body):
    """Create a Gmail Web compose URL requiring user review and send."""
    return (
        "https://mail.google.com/mail/?view=cm&fs=1"
        f"&to={quote(str(recipient).strip(), safe='')}"
        f"&su={quote(str(subject), safe='')}"
        f"&body={quote(str(body), safe='')}"
    )


def build_outlook_compose_link(recipient, subject, body):
    """Create an Outlook Web compose URL requiring user review and send."""
    return (
        "https://outlook.office.com/mail/deeplink/compose"
        f"?to={quote(str(recipient).strip(), safe='')}"
        f"&subject={quote(str(subject), safe='')}"
        f"&body={quote(str(body), safe='')}"
    )


def build_tracking_record(
    existing_record,
    report_id,
    clause_number,
    company,
    clause,
    categories,
    priority,
    status,
    notes,
    complaint_text,
    updated_at,
):
    """Create or update one session-based complaint tracking record."""
    existing_record = existing_record or {}
    return {
        "Report ID": str(report_id),
        "Clause Number": int(clause_number),
        "Website/Company": str(company),
        "Clause": str(clause),
        "Categories": str(categories),
        "Priority": str(priority),
        "Status": str(status),
        "Notes": str(notes).strip(),
        "Created At": existing_record.get("Created At", updated_at),
        "Updated At": str(updated_at),
        "Complaint Text": str(complaint_text),
    }


def _pdf_text(value):
    """Escape user/model text for ReportLab Paragraph markup."""
    return html.escape(str(value)).replace("\n", "<br/>")


def build_evidence_dataframe(
    results,
    reporting_information,
    report_id,
    generated_at,
):
    """Add report and website metadata to every analysed clause."""
    clause_results = results.reset_index(drop=True).copy()
    metadata = pd.DataFrame(
        {
            "Report ID": [report_id] * len(clause_results),
            "Generated At": [generated_at] * len(clause_results),
            "Website/Company": [
                reporting_information.get("website_name", "")
            ] * len(clause_results),
            "Terms URL": [
                reporting_information.get("terms_url", "")
            ] * len(clause_results),
            "Official Email": [
                reporting_information.get("official_email", "")
            ] * len(clause_results),
            "Official Contact Page": [
                reporting_information.get("contact_url", "")
            ] * len(clause_results),
        }
    )
    return pd.concat([metadata, clause_results], axis=1)


def build_evidence_pdf(
    results,
    reporting_information,
    report_id,
    generated_at,
    complaint_draft="",
):
    """Build a complete FinePrint evidence report in memory."""
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=17 * mm,
        bottomMargin=17 * mm,
        title="FinePrint Evidence Report",
        author="FinePrint",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "FinePrintTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1E3A8A"),
        fontSize=22,
        leading=27,
        spaceAfter=8,
    )
    heading_style = ParagraphStyle(
        "FinePrintHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#1E3A8A"),
        fontSize=14,
        leading=18,
        spaceBefore=10,
        spaceAfter=7,
    )
    body_style = ParagraphStyle(
        "FinePrintBody",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#1F2937"),
    )
    small_style = ParagraphStyle(
        "FinePrintSmall",
        parent=body_style,
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#475569"),
    )

    story = [
        Paragraph("FinePrint Evidence Report", title_style),
        Paragraph(
            _pdf_text(f"Report ID: {report_id}"),
            small_style,
        ),
        Paragraph(
            _pdf_text(f"Generated: {generated_at}"),
            small_style,
        ),
        Spacer(1, 7 * mm),
        Paragraph("Website and source information", heading_style),
    ]

    website_data = [
        [
            Paragraph("Website/company", body_style),
            Paragraph(
                _pdf_text(
                    reporting_information.get("website_name", "")
                    or "Not provided"
                ),
                body_style,
            ),
        ],
        [
            Paragraph("Terms URL", body_style),
            Paragraph(
                _pdf_text(
                    reporting_information.get("terms_url", "")
                    or "Not provided"
                ),
                body_style,
            ),
        ],
        [
            Paragraph("Official email", body_style),
            Paragraph(
                _pdf_text(
                    reporting_information.get("official_email", "")
                    or "Not provided"
                ),
                body_style,
            ),
        ],
        [
            Paragraph("Contact page", body_style),
            Paragraph(
                _pdf_text(
                    reporting_information.get("contact_url", "")
                    or "Not provided"
                ),
                body_style,
            ),
        ],
    ]
    website_table = Table(
        website_data,
        colWidths=[42 * mm, 120 * mm],
        repeatRows=0,
    )
    website_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E0F2FE")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend([website_table, Spacer(1, 6 * mm)])

    unfair_results = results[
        results["Verdict"] == "POTENTIALLY UNFAIR"
    ]
    fair_count = len(results) - len(unfair_results)
    high_priority_count = int(
        (unfair_results["Review Priority"] == "HIGH").sum()
    )
    category_names = set()
    for categories in unfair_results["Detected Categories"].tolist():
        category_names.update(
            category.strip()
            for category in str(categories).split("|")
            if category.strip() and category.strip().lower() != "none"
        )

    story.append(Paragraph("Analysis summary", heading_style))
    summary_data = [
        ["Total clauses", str(len(results))],
        ["Potentially unfair", str(len(unfair_results))],
        ["Fair", str(fair_count)],
        ["High-priority clauses", str(high_priority_count)],
        ["Categories detected", str(len(category_names))],
    ]
    summary_table = Table(
        summary_data,
        colWidths=[82 * mm, 80 * mm],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2FF")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend([summary_table, Spacer(1, 6 * mm)])

    story.append(Paragraph("Flagged clauses", heading_style))
    if unfair_results.empty:
        story.append(
            Paragraph(
                "No potentially unfair clauses were identified.",
                body_style,
            )
        )
    else:
        for _, row in unfair_results.iterrows():
            story.extend(
                [
                    Paragraph(
                        _pdf_text(
                            f"Clause {int(row['Clause Number'])} — "
                            f"{row['Review Priority']} priority"
                        ),
                        heading_style,
                    ),
                    Paragraph(_pdf_text(row["Clause"]), body_style),
                    Spacer(1, 2 * mm),
                ]
            )
            evidence_data = [
                [
                    Paragraph("Categories", small_style),
                    Paragraph(
                        _pdf_text(row["Detected Categories"]),
                        small_style,
                    ),
                ],
                [
                    Paragraph("Unfair probability", small_style),
                    Paragraph(
                        f"{float(row['Unfair Probability']):.2%}",
                        small_style,
                    ),
                ],
                [
                    Paragraph("Model confidence", small_style),
                    Paragraph(
                        f"{float(row['Confidence']):.2%}",
                        small_style,
                    ),
                ],
                [
                    Paragraph("Review priority", small_style),
                    Paragraph(_pdf_text(row["Review Priority"]), small_style),
                ],
            ]
            evidence_table = Table(
                evidence_data,
                colWidths=[42 * mm, 120 * mm],
            )
            evidence_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#FFF7ED")),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.extend([evidence_table, Spacer(1, 4 * mm)])

    if str(complaint_draft).strip():
        story.extend(
            [
                PageBreak(),
                Paragraph("Editable complaint draft", heading_style),
                Paragraph(_pdf_text(complaint_draft), body_style),
            ]
        )

    story.extend(
        [
            Spacer(1, 7 * mm),
            Paragraph("Assessment notice", heading_style),
            Paragraph(
                (
                    "FinePrint provides an automated screening result for "
                    "human review. A potentially unfair classification is "
                    "not a legal determination. Verify the clause, source, "
                    "recipient, and requested action before using this report."
                ),
                small_style,
            ),
        ]
    )

    document.build(story)
    return buffer.getvalue()


def render_results_table(results):
    rows = []
    for _, row in results.iterrows():
        verdict_class = (
            "verdict-unfair"
            if row["Verdict"] == "POTENTIALLY UNFAIR"
            else "verdict-fair"
        )
        priority_class = f"priority-{str(row['Review Priority']).lower()}"
        rows.append(
            "<tr>"
            f"<td>{int(row['Clause Number'])}</td>"
            f"<td class='clause-cell'>{html.escape(str(row['Clause']))}</td>"
            f"<td><span class='verdict-chip {verdict_class}'>"
            f"{html.escape(str(row['Verdict']))}</span></td>"
            f"<td>{float(row['Unfair Probability']):.2%}</td>"
            f"<td>{float(row['Confidence']):.2%}</td>"
            f"<td><span class='priority-chip {priority_class}'>"
            f"{html.escape(str(row['Review Priority']))}</span></td>"
            f"<td>{html.escape(str(row['Detected Categories']))}</td>"
            "</tr>"
        )

    table_html = """
    <div class="table-shell">
        <table class="result-table">
            <thead>
                <tr>
                    <th>#</th>
                    <th>Clause</th>
                    <th>Verdict</th>
                    <th>Unfair probability</th>
                    <th>Confidence</th>
                    <th>Priority</th>
                    <th>Categories</th>
                </tr>
            </thead>
            <tbody>{}</tbody>
        </table>
    </div>
    """.format("".join(rows))
    render_html(table_html)


def render_clause_cards(results):
    for _, row in results.iterrows():
        priority = str(row["Review Priority"])
        priority_class = f"priority-{priority.lower()}"
        verdict_class = (
            "verdict-unfair"
            if row["Verdict"] == "POTENTIALLY UNFAIR"
            else "verdict-fair"
        )
        card_html = f"""
        <article class="clause-card {priority_class}">
            <div class="clause-head">
                <span class="clause-number">Clause {int(row['Clause Number'])}</span>
                <span class="verdict-chip {verdict_class}">
                    {html.escape(str(row['Verdict']))}
                </span>
            </div>
            <div class="clause-copy">{html.escape(str(row['Clause']))}</div>
            <div class="clause-meta">
                <span class="meta-pill">Priority: {html.escape(priority)}</span>
                <span class="meta-pill">Confidence: {float(row['Confidence']):.2%}</span>
                <span class="meta-pill">Categories: {html.escape(str(row['Detected Categories']))}</span>
            </div>
        </article>
        """
        render_html(card_html)


render_html(
    """
    <section class="hero-card">
        <div class="brand-row">
            <div class="brand-icon">🔎</div>
            <h1 class="brand-title">Fine<span class="gradient-text">Print</span></h1>
        </div>
        <p class="hero-copy">
            Turn dense Terms of Service into a clear clause-by-clause risk map.
            FinePrint detects potentially unfair language, explains the category,
            and prioritizes the clauses that deserve attention.
        </p>
        <div class="tag-row">
            <span class="tag"><span class="live-dot"></span> Analysis engine ready</span>
            <span class="tag">8 unfair-term categories</span>
            <span class="tag">Clause-level confidence</span>
            <span class="tag">CSV export</span>
        </div>
    </section>
    """,
    unsafe_allow_html=True,
)

if "reporting_information" not in st.session_state:
    st.session_state["reporting_information"] = {
        "website_name": "",
        "terms_url": "",
        "official_email": "",
        "contact_url": "",
    }

if "complaint_tracker" not in st.session_state:
    st.session_state["complaint_tracker"] = {}

saved_reporting_information = st.session_state[
    "reporting_information"
]

render_html(
    """
    <div class="panel">
        <div class="section-kicker">Reporting details</div>
        <div class="section-title">Website and official contact</div>
        <p class="section-copy">
            Add the service details that should appear in the evidence report
            and editable complaint. These fields do not change the model prediction.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander(
    "Enter website and official contact details",
    expanded=True,
):
    report_col1, report_col2 = st.columns(2)

    with report_col1:
        website_name = st.text_input(
            "Website or company name",
            value=saved_reporting_information["website_name"],
            placeholder="Example: Example Platform",
        )

        terms_url = st.text_input(
            "Terms of Service URL",
            value=saved_reporting_information["terms_url"],
            placeholder="https://example.com/terms",
        )

    with report_col2:
        official_email = st.text_input(
            "Official support or legal email",
            value=saved_reporting_information["official_email"],
            placeholder="legal@example.com",
        )

        contact_url = st.text_input(
            "Official contact-page URL",
            value=saved_reporting_information["contact_url"],
            placeholder="https://example.com/contact",
        )

st.session_state["reporting_information"] = {
    "website_name": website_name.strip(),
    "terms_url": terms_url.strip(),
    "official_email": official_email.strip(),
    "contact_url": contact_url.strip(),
}

if any(st.session_state["reporting_information"].values()):
    with st.expander("Preview saved reporting information"):
        preview = st.session_state["reporting_information"]
        st.write(
            "**Website/company:**",
            preview["website_name"] or "Not provided",
        )
        st.write(
            "**Terms URL:**",
            preview["terms_url"] or "Not provided",
        )
        st.write(
            "**Official email:**",
            preview["official_email"] or "Not provided",
        )
        st.write(
            "**Contact page:**",
            preview["contact_url"] or "Not provided",
        )

render_html(
    """
    <div class="panel">
        <div class="section-kicker">Document scanner</div>
        <div class="section-title">Analyze Terms of Service</div>
        <p class="section-copy">
            Paste one clause or a complete document. FinePrint will split the text,
            score every clause and highlight potential risks.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

document_text = st.text_area(
    "Terms of Service text",
    height=260,
    placeholder=(
        "Example: We may modify these terms at any time without prior notice.\n\n"
        "Paste additional clauses or a complete Terms of Service document here..."
    ),
    label_visibility="collapsed",
)

analyze_clicked = st.button("Analyze document", type="primary")

if "analysis_results" not in st.session_state:
    st.session_state["analysis_results"] = None

if analyze_clicked:
    st.session_state["analysis_results"] = None

    try:
        st.session_state["analysis_results"] = analyze_document(
            document_text
        )
    except ValueError as error:
        render_html(
            f'<div class="error-card">{html.escape(str(error))}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.session_state.pop("complaint_draft_editor", None)
        st.session_state.pop("complaint_clause_number", None)

        india_timezone = timezone(
            timedelta(hours=5, minutes=30)
        )
        report_time = datetime.now(india_timezone)
        st.session_state["report_id"] = (
            "FP-"
            + report_time.strftime("%Y%m%d-%H%M%S-")
            + uuid4().hex[:6].upper()
        )
        st.session_state["report_generated_at"] = (
            report_time.strftime("%d %B %Y, %I:%M %p IST")
        )

results = st.session_state["analysis_results"]

if results is not None:
    if "report_id" not in st.session_state:
        india_timezone = timezone(
            timedelta(hours=5, minutes=30)
        )
        report_time = datetime.now(india_timezone)
        st.session_state["report_id"] = (
            "FP-"
            + report_time.strftime("%Y%m%d-%H%M%S-")
            + uuid4().hex[:6].upper()
        )
        st.session_state["report_generated_at"] = (
            report_time.strftime("%d %B %Y, %I:%M %p IST")
        )

    unfair_count = int(
        (results["Verdict"] == "POTENTIALLY UNFAIR").sum()
    )
    fair_count = len(results) - unfair_count

    render_html(
        f"""
        <div class="metric-grid">
            <div class="metric-card cyan">
                <div class="metric-label">Total clauses</div>
                <div class="metric-value">{len(results)}</div>
            </div>
            <div class="metric-card rose">
                <div class="metric-label">Potentially unfair</div>
                <div class="metric-value">{unfair_count}</div>
            </div>
            <div class="metric-card green">
                <div class="metric-label">Fair</div>
                <div class="metric-value">{fair_count}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_html(
        '<div class="section-kicker">Detailed assessment</div>'
        '<div class="section-title">Clause analysis</div>',
        unsafe_allow_html=True,
    )
    render_results_table(results)

    render_html(
        '<div class="section-kicker">Risk map</div>'
        '<div class="section-title">Highlighted clauses</div>',
        unsafe_allow_html=True,
    )
    render_clause_cards(results)

    st.download_button(
        "Download analysis as CSV",
        data=results.to_csv(index=False).encode("utf-8"),
        file_name="fineprint_analysis.csv",
        mime="text/csv",
    )

    render_html(
        """
        <div class="panel">
            <div class="section-kicker">Action centre</div>
            <div class="section-title">Report a flagged clause</div>
            <p class="section-copy">
                Select a potentially unfair clause and generate an editable,
                evidence-based complaint. FinePrint will never send it
                automatically; review the message before using it.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    unfair_results = results[
        results["Verdict"] == "POTENTIALLY UNFAIR"
    ].copy()

    if unfair_results.empty:
        render_html(
            """
            <div class="empty-card">
                No potentially unfair clause was identified, so there is
                currently no complaint draft to generate.
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        clause_lookup = {
            int(row["Clause Number"]): str(row["Clause"])
            for _, row in unfair_results.iterrows()
        }

        selected_clause_number = st.selectbox(
            "Select a flagged clause",
            options=list(clause_lookup.keys()),
            format_func=lambda number: (
                f"Clause {number}: "
                f"{clause_lookup[number][:120]}"
                + ("..." if len(clause_lookup[number]) > 120 else "")
            ),
            key="complaint_clause_selector",
        )

        selected_row = unfair_results[
            unfair_results["Clause Number"] == selected_clause_number
        ].iloc[0]

        if st.button(
            "Generate complaint draft",
            key="generate_complaint_draft",
        ):
            st.session_state["complaint_draft_editor"] = (
                build_complaint_draft(
                    selected_row,
                    st.session_state["reporting_information"],
                )
            )
            st.session_state["complaint_clause_number"] = (
                selected_clause_number
            )

            tracking_key = (
                f"{st.session_state['report_id']}-"
                f"C{selected_clause_number}"
            )
            st.session_state["active_tracking_key"] = tracking_key
            india_timezone = timezone(
                timedelta(hours=5, minutes=30)
            )
            tracking_time = datetime.now(india_timezone).strftime(
                "%d %B %Y, %I:%M %p IST"
            )
            existing_record = st.session_state[
                "complaint_tracker"
            ].get(tracking_key)
            st.session_state["complaint_tracker"][tracking_key] = (
                build_tracking_record(
                    existing_record=existing_record,
                    report_id=st.session_state["report_id"],
                    clause_number=selected_clause_number,
                    company=(
                        st.session_state["reporting_information"].get(
                            "website_name",
                            "",
                        )
                    ),
                    clause=selected_row["Clause"],
                    categories=selected_row["Detected Categories"],
                    priority=selected_row["Review Priority"],
                    status=(
                        existing_record.get("Status", "Draft")
                        if existing_record
                        else "Draft"
                    ),
                    notes=(
                        existing_record.get("Notes", "")
                        if existing_record
                        else ""
                    ),
                    complaint_text=st.session_state[
                        "complaint_draft_editor"
                    ],
                    updated_at=tracking_time,
                )
            )

        if st.session_state.get("complaint_draft_editor"):
            active_clause = st.session_state.get(
                "complaint_clause_number",
                selected_clause_number,
            )

            st.caption(
                f"Editable complaint draft for Clause {active_clause}. "
                "Review every detail before downloading or sending it."
            )

            edited_complaint = st.text_area(
                "Editable complaint",
                height=430,
                key="complaint_draft_editor",
            )

            company_name = (
                st.session_state["reporting_information"].get(
                    "website_name",
                    "service",
                )
                or "service"
            )
            safe_company_name = re.sub(
                r"[^A-Za-z0-9_-]+",
                "_",
                company_name,
            ).strip("_").lower() or "service"

            st.download_button(
                "Download complaint as TXT",
                data=edited_complaint.encode("utf-8"),
                file_name=(
                    f"fineprint_complaint_{safe_company_name}_"
                    f"clause_{active_clause}.txt"
                ),
                mime="text/plain",
                key="download_complaint_txt",
            )

            render_html(
                """
                <div class="panel">
                    <div class="section-kicker">Contact actions</div>
                    <div class="section-title">Review and contact the service</div>
                    <p class="section-copy">
                        Copy the final complaint, open a prepared email draft,
                        or visit the official contact page. FinePrint never
                        sends or submits the complaint automatically.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.code(
                edited_complaint,
                language=None,
                wrap_lines=True,
            )
            st.caption(
                "Use the copy icon in the complaint box above. "
                "Review the recipient and message before sending."
            )

            official_email = st.session_state[
                "reporting_information"
            ].get("official_email", "").strip()
            contact_page = st.session_state[
                "reporting_information"
            ].get("contact_url", "").strip()
            email_subject = (
                "Request to review a potentially unfair "
                "Terms of Service clause"
            )

            if is_placeholder_contact(official_email):
                st.warning(
                    "The email uses a reserved demonstration domain "
                    "(.example, .test, .invalid or .localhost). It cannot "
                    "receive a real complaint. Enter a verified official "
                    "email before testing the sending workflow."
                )
            elif is_valid_email(official_email):
                st.markdown("**Choose how to open the prepared email:**")
                gmail_column, outlook_column, default_email_column = (
                    st.columns(3)
                )
                gmail_link = build_gmail_compose_link(
                    official_email,
                    email_subject,
                    edited_complaint,
                )
                outlook_link = build_outlook_compose_link(
                    official_email,
                    email_subject,
                    edited_complaint,
                )
                default_email_link = build_mailto_link(
                    official_email,
                    email_subject,
                    edited_complaint,
                )

                with gmail_column:
                    st.link_button(
                        "Open Gmail draft",
                        gmail_link,
                        use_container_width=True,
                    )

                with outlook_column:
                    st.link_button(
                        "Open Outlook draft",
                        outlook_link,
                        use_container_width=True,
                    )

                with default_email_column:
                    st.link_button(
                        "Open default email app",
                        default_email_link,
                        use_container_width=True,
                    )
            elif official_email:
                st.warning(
                    "The official email format is invalid. "
                    "Correct it in Reporting details."
                )
            else:
                st.info(
                    "Add a verified official email in Reporting details "
                    "to enable Gmail, Outlook and default-email drafts."
                )

            if is_placeholder_contact(contact_page):
                st.warning(
                    "The contact URL uses a reserved demonstration domain, "
                    "so no real page exists. Replace it with the verified "
                    "official support or legal contact page."
                )
            elif is_valid_http_url(contact_page):
                st.link_button(
                    "Open verified official contact page",
                    contact_page,
                    use_container_width=True,
                )
            elif contact_page:
                st.warning(
                    "The contact-page URL must be a complete real address "
                    "beginning with http:// or https://."
                )
            else:
                st.info(
                    "Add a verified official contact-page URL in Reporting "
                    "details to enable this action."
                )

            st.caption(
                "Opening an email draft or contact page does not confirm "
                "delivery. Mark the complaint as Sent only after you submit it."
            )

            render_html(
                """
                <div class="panel">
                    <div class="section-kicker">Complaint tracking</div>
                    <div class="section-title">Update complaint status</div>
                    <p class="section-copy">
                        Record whether this complaint is a draft, has been
                        sent, received a response, or has been resolved.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            tracking_key = st.session_state.get("active_tracking_key")
            if tracking_key:
                tracking_record = st.session_state[
                    "complaint_tracker"
                ][tracking_key]
                status_options = [
                    "Draft",
                    "Sent",
                    "Responded",
                    "Resolved",
                ]
                current_status = tracking_record.get("Status", "Draft")
                status_index = (
                    status_options.index(current_status)
                    if current_status in status_options
                    else 0
                )

                selected_status = st.selectbox(
                    "Complaint status",
                    options=status_options,
                    index=status_index,
                    key=f"tracking_status_{tracking_key}",
                )
                tracking_notes = st.text_area(
                    "Tracking notes",
                    value=tracking_record.get("Notes", ""),
                    placeholder=(
                        "Example: Sent through the official support email "
                        "and saved the confirmation number."
                    ),
                    height=120,
                    key=f"tracking_notes_{tracking_key}",
                )

                if st.button(
                    "Update complaint status",
                    key=f"update_tracking_{tracking_key}",
                ):
                    india_timezone = timezone(
                        timedelta(hours=5, minutes=30)
                    )
                    updated_time = datetime.now(india_timezone).strftime(
                        "%d %B %Y, %I:%M %p IST"
                    )
                    st.session_state["complaint_tracker"][tracking_key] = (
                        build_tracking_record(
                            existing_record=tracking_record,
                            report_id=tracking_record["Report ID"],
                            clause_number=tracking_record["Clause Number"],
                            company=tracking_record["Website/Company"],
                            clause=tracking_record["Clause"],
                            categories=tracking_record["Categories"],
                            priority=tracking_record["Priority"],
                            status=selected_status,
                            notes=tracking_notes,
                            complaint_text=edited_complaint,
                            updated_at=updated_time,
                        )
                    )
                    st.success(
                        f"Complaint status updated to {selected_status}."
                    )

                tracker_records = list(
                    st.session_state["complaint_tracker"].values()
                )
                tracker_dataframe = pd.DataFrame(tracker_records)
                display_columns = [
                    "Report ID",
                    "Clause Number",
                    "Website/Company",
                    "Categories",
                    "Priority",
                    "Status",
                    "Created At",
                    "Updated At",
                    "Notes",
                ]
                st.dataframe(
                    tracker_dataframe[display_columns],
                    use_container_width=True,
                    hide_index=True,
                )
                st.download_button(
                    "Download complaint tracking history as CSV",
                    data=tracker_dataframe.to_csv(index=False).encode("utf-8"),
                    file_name="fineprint_complaint_tracking.csv",
                    mime="text/csv",
                    key="download_complaint_tracking",
                )
                st.caption(
                    "Tracking records are stored only for the current "
                    "Streamlit session. Download the CSV before closing "
                    "or restarting the app."
                )

    render_html(
        """
        <div class="panel">
            <div class="section-kicker">Evidence report</div>
            <div class="section-title">Complete analysis evidence</div>
            <p class="section-copy">
                Download a formal PDF containing every flagged clause,
                or an enhanced CSV containing metadata for every analysed
                clause. The PDF also includes the editable complaint when
                one has been generated.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    report_id = st.session_state["report_id"]
    report_generated_at = st.session_state["report_generated_at"]
    report_categories = set()
    for category_value in unfair_results["Detected Categories"].tolist():
        report_categories.update(
            category.strip()
            for category in str(category_value).split("|")
            if category.strip() and category.strip().lower() != "none"
        )

    high_priority_count = int(
        (unfair_results["Review Priority"] == "HIGH").sum()
    )

    st.caption(
        f"Report ID: {report_id} · Generated: {report_generated_at}"
    )

    report_col1, report_col2, report_col3, report_col4 = st.columns(4)
    report_col1.metric("Clauses analysed", len(results))
    report_col2.metric("Potentially unfair", len(unfair_results))
    report_col3.metric("High priority", high_priority_count)
    report_col4.metric("Categories", len(report_categories))

    enhanced_report = build_evidence_dataframe(
        results,
        st.session_state["reporting_information"],
        report_id,
        report_generated_at,
    )

    try:
        pdf_report = build_evidence_pdf(
            results,
            st.session_state["reporting_information"],
            report_id,
            report_generated_at,
            st.session_state.get("complaint_draft_editor", ""),
        )
    except Exception as report_error:
        render_html(
            (
                '<div class="error-card">'
                "Evidence PDF generation failed: "
                f"{html.escape(str(report_error))}"
                "</div>"
            ),
            unsafe_allow_html=True,
        )
    else:
        download_pdf_column, download_csv_column = st.columns(2)

        with download_pdf_column:
            st.download_button(
                "Download complete evidence report as PDF",
                data=pdf_report,
                file_name=f"fineprint_evidence_{report_id.lower()}.pdf",
                mime="application/pdf",
                key="download_evidence_pdf",
            )

        with download_csv_column:
            st.download_button(
                "Download enhanced evidence report as CSV",
                data=enhanced_report.to_csv(index=False).encode("utf-8"),
                file_name=f"fineprint_evidence_{report_id.lower()}.csv",
                mime="text/csv",
                key="download_evidence_csv",
            )
else:
    render_html(
        """
        <div class="empty-card">
            Your clause-level assessment will appear here after you select
            <strong>Analyze document</strong>.
        </div>
        """,
        unsafe_allow_html=True,
    )
