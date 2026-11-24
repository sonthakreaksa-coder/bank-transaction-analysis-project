"""Simple Streamlit view of the bank transaction analysis."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).parent

st.set_page_config(
    page_title="Bank transaction analysis",
    layout="wide",
)


@st.cache_data
def load_cleaned():
    cols = [
        "TransactionID",
        "CustomerID",
        "CustGender",
        "CustLocation",
        "CustAccountBalance",
        "TransactionDate",
        "TransactionTime",
        "TransactionAmount (INR)",
        "Age",
    ]
    df = pd.read_csv(ROOT / "cleaned_dataset.csv", usecols=cols)
    df["TransactionDate"] = pd.to_datetime(df["TransactionDate"])
    df["hour"] = pd.to_datetime(df["TransactionTime"], format="%H:%M:%S", errors="coerce").dt.hour
    return df


@st.cache_data
def load_rfm():
    return pd.read_csv(ROOT / "RFM.csv")


@st.cache_data
def load_fraud():
    return pd.read_csv(ROOT / "fraud_dataset.csv")


@st.cache_data
def load_foreign():
    return pd.read_csv(ROOT / "foreign_customer_dataset.csv")


clean = load_cleaned()
rfm = load_rfm()
fraud = load_fraud()
foreign = load_foreign()

st.title("Bank Transaction Analysis")
st.caption("Aug–Oct 2016 transaction data")

tab_overview, tab_customers, tab_fraud, tab_nri = st.tabs(
    ["Overview", "Customer segments (RFM)", "Fraud risk", "Overseas customers"]
)

with tab_overview:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Clean transactions", f"{len(clean):,}")
    c2.metric("Customers", f"{clean['CustomerID'].nunique():,}")
    c3.metric("Total spend (INR)", f"₹{clean['TransactionAmount (INR)'].sum()/1e7:.1f} Cr")
    c4.metric("Median ticket (INR)", f"₹{clean['TransactionAmount (INR)'].median():,.0f}")

    st.subheader("Daily transaction volume")
    daily = clean.groupby("TransactionDate").size().reset_index(name="transactions")
    fig = px.line(daily, x="TransactionDate", y="transactions", labels={"transactions": "Transactions", "TransactionDate": "Date"})
    fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=320)
    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)
    with left:
        st.subheader("Top cities by volume")
        cities = (
            clean["CustLocation"]
            .value_counts()
            .head(10)
            .rename_axis("City")
            .reset_index(name="Transactions")
        )
        fig = px.bar(cities, x="Transactions", y="City", orientation="h")
        fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=360, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.subheader("Transactions by hour of day")
        hours = clean["hour"].value_counts().sort_index().reset_index()
        hours.columns = ["Hour", "Transactions"]
        fig = px.bar(hours, x="Hour", y="Transactions")
        fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Who spends more?")
    g = (
        clean.groupby("CustGender")
        .agg(
            transactions=("TransactionID", "count"),
            avg_ticket=("TransactionAmount (INR)", "mean"),
            median_ticket=("TransactionAmount (INR)", "median"),
        )
        .reset_index()
    )
    st.dataframe(g, use_container_width=True, hide_index=True)
    st.caption("Women are a smaller share of volume but have a higher average ticket.")

with tab_customers:
    st.subheader("RFM segments (one row per customer)")
    seg = rfm["Segment_Final"].value_counts().reset_index()
    seg.columns = ["Segment", "Customers"]
    fig = px.bar(seg, x="Customers", y="Segment", orientation="h")
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=420, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)

    stats = (
        rfm.groupby("Segment_Final")
        .agg(
            customers=("CustomerID", "count"),
            avg_monetary=("Monetary", "mean"),
            median_monetary=("Monetary", "median"),
            avg_frequency=("Frequency", "mean"),
            avg_recency_days=("Recency", "mean"),
        )
        .round(1)
        .sort_values("customers", ascending=False)
        .reset_index()
        .rename(columns={"Segment_Final": "Segment"})
    )
    st.dataframe(stats, use_container_width=True, hide_index=True)
    st.caption(
        "Most people only show up once in this window. Champions / Elite spent more or came back."
    )

with tab_fraud:
    c1, c2, c3 = st.columns(3)
    c1.metric("Flagged transactions", f"{len(fraud):,}")
    c2.metric("Share of spend", f"{fraud['TransactionAmount (INR)'].sum() / clean['TransactionAmount (INR)'].sum() * 100:.1f}%")
    c3.metric("Critical cases", f"{(fraud['Segment'] == 'Critical').sum():,}")

    left, right = st.columns(2)
    with left:
        pri = fraud["Segment"].value_counts().reset_index()
        pri.columns = ["Priority", "Count"]
        fig = px.bar(pri, x="Priority", y="Count")
        fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, use_container_width=True)
    with right:
        tod = fraud["TimeOfDay"].value_counts().reset_index()
        tod.columns = ["Time of day", "Count"]
        fig = px.pie(tod, names="Time of day", values="Count")
        fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Highest-risk transactions")
    show = fraud.sort_values("RiskScore", ascending=False)[
        [
            "TransactionID",
            "CustomerID",
            "CustLocation",
            "TransactionAmount (INR)",
            "RiskScore",
            "Segment",
            "TimeOfDay",
        ]
    ].head(25)
    st.dataframe(show, use_container_width=True, hide_index=True)

with tab_nri:
    st.metric("Overseas transactions", f"{len(foreign):,}")
    st.metric("Average ticket vs domestic", f"₹{foreign['TransactionAmount (INR)'].mean():,.0f} vs ₹{clean['TransactionAmount (INR)'].mean():,.0f}")
    loc = foreign["CustLocation"].value_counts().head(12).rename_axis("City").reset_index(name="Transactions")
    fig = px.bar(loc, x="Transactions", y="City", orientation="h")
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=400, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Mostly Dubai, then Singapore / GCC cities.")
