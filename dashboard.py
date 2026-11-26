from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).parent
DATA = ROOT / "data"

st.set_page_config(page_title="Bank transactions", layout="wide")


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
    df = pd.read_csv(DATA / "cleaned_dataset.csv", usecols=cols)
    df["TransactionDate"] = pd.to_datetime(df["TransactionDate"])
    df["hour"] = pd.to_datetime(
        df["TransactionTime"], format="%H:%M:%S", errors="coerce"
    ).dt.hour
    return df


@st.cache_data
def load_rfm():
    return pd.read_csv(DATA / "RFM.csv")


@st.cache_data
def load_fraud():
    return pd.read_csv(DATA / "fraud_dataset.csv")


@st.cache_data
def load_foreign():
    return pd.read_csv(DATA / "foreign_customer_dataset.csv")


df = load_cleaned()
rfm = load_rfm()
fraud = load_fraud()
foreign = load_foreign()

st.title("Bank transactions, 2016")
st.caption("August–October 2016. Same figures as the notebook.")

overview, segments, outliers, overseas = st.tabs(
    ["Overview", "RFM", "Outliers", "Outside India"]
)

with overview:
    a, b, c, d = st.columns(4)
    a.metric("Transactions", f"{len(df):,}")
    b.metric("Customers", f"{df['CustomerID'].nunique():,}")
    c.metric("Total spend", f"₹{df['TransactionAmount (INR)'].sum()/1e7:.1f} Cr")
    d.metric("Median amount", f"₹{df['TransactionAmount (INR)'].median():,.0f}")

    daily = df.groupby("TransactionDate").size().reset_index(name="n")
    fig = px.line(daily, x="TransactionDate", y="n")
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)
    with left:
        st.subheader("Cities")
        cities = (
            df["CustLocation"]
            .value_counts()
            .head(10)
            .rename_axis("city")
            .reset_index(name="n")
        )
        fig = px.bar(cities, x="n", y="city", orientation="h")
        fig.update_layout(
            yaxis={"categoryorder": "total ascending"},
            height=360,
            margin=dict(l=0, r=0, t=10, b=0),
        )
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.subheader("Hour of day")
        hours = df["hour"].value_counts().sort_index().reset_index()
        hours.columns = ["hour", "n"]
        fig = px.bar(hours, x="hour", y="n")
        fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("By gender")
    g = (
        df.groupby("CustGender")
        .agg(
            n=("TransactionID", "count"),
            avg=("TransactionAmount (INR)", "mean"),
            median=("TransactionAmount (INR)", "median"),
        )
        .reset_index()
    )
    st.dataframe(g, use_container_width=True, hide_index=True)
    st.caption("Women are a smaller share of transactions and have a slightly higher average amount.")

with segments:
    st.write(
        "Most customers have only one transaction in this window, so frequency does not separate them much."
    )
    seg = rfm["Segment_Final"].value_counts().reset_index()
    seg.columns = ["segment", "customers"]
    fig = px.bar(seg, x="customers", y="segment", orientation="h")
    fig.update_layout(
        yaxis={"categoryorder": "total ascending"},
        height=420,
        margin=dict(l=0, r=0, t=10, b=0),
    )
    st.plotly_chart(fig, use_container_width=True)

    stats = (
        rfm.groupby("Segment_Final")
        .agg(
            customers=("CustomerID", "count"),
            avg_spend=("Monetary", "mean"),
            median_spend=("Monetary", "median"),
            avg_freq=("Frequency", "mean"),
            avg_recency=("Recency", "mean"),
        )
        .round(1)
        .sort_values("customers", ascending=False)
        .reset_index()
    )
    st.dataframe(stats, use_container_width=True, hide_index=True)

with outliers:
    a, b, c = st.columns(3)
    a.metric("Flagged", f"{len(fraud):,}")
    b.metric(
        "% of spend",
        f"{fraud['TransactionAmount (INR)'].sum() / df['TransactionAmount (INR)'].sum() * 100:.1f}%",
    )
    c.metric("Critical", f"{(fraud['Segment'] == 'Critical').sum():,}")
    st.caption("Statistical outliers. The original file has no fraud labels.")

    left, right = st.columns(2)
    with left:
        pri = fraud["Segment"].value_counts().reset_index()
        pri.columns = ["priority", "n"]
        fig = px.bar(pri, x="priority", y="n")
        fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, use_container_width=True)
    with right:
        tod = fraud["TimeOfDay"].value_counts().reset_index()
        tod.columns = ["when", "n"]
        fig = px.pie(tod, names="when", values="n")
        fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, use_container_width=True)

    cols = [
        "TransactionID",
        "CustomerID",
        "CustLocation",
        "TransactionAmount (INR)",
        "RiskScore",
        "Segment",
        "TimeOfDay",
    ]
    st.dataframe(
        fraud.sort_values("RiskScore", ascending=False)[cols].head(20),
        use_container_width=True,
        hide_index=True,
    )

with overseas:
    st.metric("Rows", f"{len(foreign):,}")
    st.metric(
        "Avg amount vs everyone",
        f"₹{foreign['TransactionAmount (INR)'].mean():,.0f} vs ₹{df['TransactionAmount (INR)'].mean():,.0f}",
    )
    loc = (
        foreign["CustLocation"]
        .value_counts()
        .head(12)
        .rename_axis("city")
        .reset_index(name="n")
    )
    fig = px.bar(loc, x="n", y="city", orientation="h")
    fig.update_layout(
        yaxis={"categoryorder": "total ascending"},
        height=400,
        margin=dict(l=0, r=0, t=10, b=0),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Dubai is the most common city. Singapore and Gulf cities follow.")
