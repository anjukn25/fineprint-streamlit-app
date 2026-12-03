import html
import re
import unicodedata
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st


st.set_page_config(page_title="FinePrint", page_icon="🔎", layout="wide")
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0E1117;
        color: #FAFAFA;
    }

    [data-testid="stHeader"] {
        background-color: #0E1117;
    }

    [data-testid="stAppViewContainer"] {
        background-color: #0E1117;
    }

    h1, h2, h3, p, label {
        color: #FAFAFA !important;
    }

    textarea {
        background-color: #161B22 !important;
        color: #FAFAFA !important;
    }

    [data-testid="stMetric"] {
        background-color: #161B22;
        border: 1px solid #30363D;
        border-radius: 10px;
        padding: 15px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load_pipeline():
    return joblib.load(Path(__file__).with_name("fineprint_pipeline_bundle.joblib"))


PIPELINE = load_pipeline()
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
    return [normalize_text(block) for block in blocks if len(normalize_text(block).split()) >= 4]


def analyze_document(text):
    clauses = split_document(text)
    if not clauses:
        raise ValueError("Enter at least one clause containing four or more words.")

    binary_features = BINARY["vectorizer"].transform(clauses)
    unfair_probabilities = BINARY["model"].predict_proba(binary_features)[:, 1]
    binary_predictions = (unfair_probabilities >= BINARY["threshold"]).astype(int)

    category_features = MULTILABEL["vectorizer"].transform(clauses)
    category_probabilities = MULTILABEL["model"].predict_proba(category_features)
    category_predictions = (category_probabilities >= MULTILABEL["thresholds"]).astype(int)
    any_category = (category_predictions.sum(axis=1) > 0).astype(int)

    if INTEGRATION_RULE == "Binary Only":
        final_predictions = binary_predictions
    elif INTEGRATION_RULE == "Categories Only":
        final_predictions = any_category
    else:
        final_predictions = np.logical_or(binary_predictions, any_category).astype(int)

    rows = []
    for index, clause in enumerate(clauses):
        category_ids = np.where(category_predictions[index] == 1)[0].tolist()
        categories = [LABEL_NAMES[int(label_id)] for label_id in category_ids]
        category_scores = [float(category_probabilities[index, label_id]) for label_id in category_ids]
        is_unfair = bool(final_predictions[index])
        unfair_probability = float(unfair_probabilities[index])
        confidence = max([unfair_probability] + category_scores) if is_unfair else 1.0 - unfair_probability
        if not is_unfair:
            priority = "NONE"
        elif confidence >= PRIORITY["high"]:
            priority = "HIGH"
        elif confidence >= PRIORITY["medium"]:
            priority = "MEDIUM"
        else:
            priority = "LOW"
        rows.append(
            {
                "Clause Number": index + 1,
                "Clause": clause,
                "Verdict": "POTENTIALLY UNFAIR" if is_unfair else "FAIR",
                "Unfair Probability": unfair_probability,
                "Confidence": confidence,
                "Review Priority": priority,
                "Detected Categories": " | ".join(categories) if categories else "None",
            }
        )
    return pd.DataFrame(rows)


st.title("🔎 FinePrint")
st.subheader("Highlighting potentially unfair Terms of Service clauses")
st.caption(
    "Research winner: Legal-BERT. Deployment model: Calibrated Linear SVM "
    "for smaller and faster cloud inference."
)

document_text = st.text_area(
    "Paste Terms of Service text",
    height=260,
    placeholder="Paste one clause or a complete Terms of Service document...",
)

if st.button("Analyze document", type="primary"):
    try:
        results = analyze_document(document_text)
    except ValueError as error:
        st.error(str(error))
    else:
        unfair_count = int((results["Verdict"] == "POTENTIALLY UNFAIR").sum())
        fair_count = len(results) - unfair_count
        first, second, third = st.columns(3)
        first.metric("Total clauses", len(results))
        second.metric("Potentially unfair", unfair_count)
        third.metric("Fair", fair_count)

        st.dataframe(
            results.style.format(
                {"Unfair Probability": "{:.2%}", "Confidence": "{:.2%}"}
            ),
            use_container_width=True,
        )

        st.subheader("Highlighted clauses")
        colors = {"NONE": "#E8F5E9", "LOW": "#FFF9C4", "MEDIUM": "#FFE0B2", "HIGH": "#FFCDD2"}
        for _, row in results.iterrows():
            clause_html = (
                f"<div style=\"background:{colors[row['Review Priority']]};padding:12px;\">"
                f"<strong>Clause {row['Clause Number']} - {html.escape(row['Verdict'])}</strong><br>"
                f"{html.escape(row['Clause'])}<br>"
                f"<small>Categories: {html.escape(row['Detected Categories'])}</small></div>"
            )
            st.markdown(clause_html, unsafe_allow_html=True)

        st.download_button(
            "Download CSV results",
            data=results.to_csv(index=False).encode("utf-8"),
            file_name="fineprint_analysis.csv",
            mime="text/csv",
        )
