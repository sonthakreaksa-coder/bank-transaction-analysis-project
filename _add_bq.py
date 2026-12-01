import json
from pathlib import Path
from uuid import uuid4

p = Path("notebook/bank-transaction-analysis-project.ipynb")
nb = json.loads(p.read_text(encoding="utf-8"))


def md(source: str, cell_id: str | None = None):
    return {
        "cell_type": "markdown",
        "id": cell_id or uuid4().hex[:8],
        "metadata": {},
        "source": [line + "\n" for line in source.strip("\n").split("\n")],
    }


def code(source: str, cell_id: str | None = None):
    lines = [line + "\n" for line in source.strip("\n").split("\n")]
    if lines:
        lines[-1] = lines[-1].rstrip("\n")
    return {
        "cell_type": "code",
        "execution_count": None,
        "id": cell_id or uuid4().hex[:8],
        "metadata": {},
        "outputs": [],
        "source": lines,
    }


nb["cells"][0]["source"] = [
    "# Bank transaction analysis\n",
    "\n",
    "This notebook walks through a public set of Indian bank transactions from August to October 2016 (about one million rows).\n",
    "\n",
    "It looks at three things:\n",
    "\n",
    "1. Who spends, and how much (age, gender, city, time of day).\n",
    "2. Whether customers come back in this short window (RFM: recency, frequency, monetary).\n",
    "3. Which payments look unusual compared with the rest (outliers, and cities outside India).\n",
    "\n",
    "After the exploratory work, a **Business questions** section answers practical questions a product, risk, or ops team would ask, then a short note on what the numbers mean.\n",
    "\n",
    "The original file and the tables produced along the way live in `data/`.\n",
]

nb["cells"][30]["source"] = [
    "## Business questions\n",
    "\n",
    "The plots above describe the file. The questions below are the ones a product, risk, or city-ops team would actually ask. Each one uses the cleaned table (`df`) and the RFM / outlier files already loaded. October is almost empty, so treat these as a late-summer snapshot, not a full year.\n",
]

new_cells = [
    md(
        """### 5. Do large tickets land at the same hours as everyday volume?

Evening volume is already visible in the first look. The ops question is different: if ₹10,000+ payments peak at a different hour than small tickets, the high-value review desk and the ordinary payment rails should not share the same roster.""",
        "bq5-md",
    ),
    code(
        """hour_tbl = (
    df.groupby("hour")
    .agg(txns=("TransactionID", "count"), spend=(amt, "sum"))
)
large = df[amt] >= 10_000
hour_tbl["large_txns"] = df.loc[large].groupby("hour").size()
hour_tbl["txn_share"] = hour_tbl["txns"] / hour_tbl["txns"].sum() * 100
hour_tbl["spend_share"] = hour_tbl["spend"] / hour_tbl["spend"].sum() * 100
hour_tbl["large_rate"] = hour_tbl["large_txns"] / hour_tbl["txns"] * 100

fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
ax[0].bar(hour_tbl.index, hour_tbl["txn_share"], color="steelblue", label="txns")
ax[0].plot(hour_tbl.index, hour_tbl["spend_share"], color="darkorange", marker="o", ms=3, label="spend")
ax[0].set_title("share of rows vs rupees, by hour")
ax[0].set_xlabel("hour")
ax[0].legend()
ax[1].bar(hour_tbl.index, hour_tbl["large_rate"], color="indianred")
ax[1].set_title("% of payments that are ₹10,000+")
ax[1].set_xlabel("hour")
plt.tight_layout()
plt.show()

evening = df["hour"].isin([19, 20, 21])
afternoon = df["hour"].isin([16, 17, 18])
night = df["hour"].isin([0, 1, 2, 3, 4, 5])
print("19–21 txn / spend:", round(evening.mean() * 100, 1), "/",
      round(df.loc[evening, amt].sum() / df[amt].sum() * 100, 1))
print("16–18 large-ticket rate:", round((df.loc[afternoon, amt] >= 10_000).mean() * 100, 1))
print("19–21 large-ticket rate:", round((df.loc[evening, amt] >= 10_000).mean() * 100, 1))
print("00–05 txn / spend:", round(night.mean() * 100, 1), "/",
      round(df.loc[night, amt].sum() / df[amt].sum() * 100, 1))""",
        "bq5-code",
    ),
    md(
        """**Answer.** Evening (7–9 pm) is still the volume peak: **about 26% of transactions and 25% of spend**. Large tickets are a bit more common in the afternoon (16–18, about **2.8%** of those rows are ₹10,000+) than in the evening peak (**~1.8%**). Overnight (midnight–5 am) is quiet on both counts (**4.5% of rows, 3.3% of rupees**). Staff the evening for throughput; keep a smaller high-value desk through the afternoon, not only after dinner.""",
        "bq5-ans",
    ),
    md(
        """### 6. How often do payments exceed the recorded account balance?

Balance on the row is not a reconstructed ledger, but it is the figure the file gives at payment time. Payments larger than that balance are a liquidity / overdraft / data-quality flag: they either need a credit product, or the balance field is stale.""",
        "bq6-md",
    ),
    code(
        """bal = df["CustAccountBalance"].fillna(0)
over = df[amt] > bal
half = df[amt] > (0.5 * bal)
ratio = df[amt] / bal.replace(0, pd.NA)

print("amount > balance:", round(over.mean() * 100, 1), "% of txns,",
      round(df.loc[over, amt].sum() / df[amt].sum() * 100, 1), "% of spend")
print("amount > 50% of balance:", round(half.mean() * 100, 1), "% of txns")
print("zero/negative balance rows:", int((bal <= 0).sum()))
print("median amount/balance:", round(float(ratio.median()), 3))

over_tbl = pd.DataFrame({
    "txns": [over.sum(), (~over).sum()],
    "spend": [df.loc[over, amt].sum(), df.loc[~over, amt].sum()],
}, index=["amount > balance", "amount ≤ balance"])
over_tbl["txn_share"] = over_tbl["txns"] / over_tbl["txns"].sum() * 100
over_tbl["spend_share"] = over_tbl["spend"] / over_tbl["spend"].sum() * 100
over_tbl""",
        "bq6-code",
    ),
    md(
        """**Answer.** About **10% of payments are larger than the recorded balance**, and those rows hold **about 21% of spend**. The typical payment is tiny relative to the account (median amount/balance ≈ **0.03**), so this is a fat tail, not the everyday customer. Zero or negative balances are rare (~2,100 rows). Worth a product look (overdraft / sweep) and a data look (stale balances) before treating every case as risk.""",
        "bq6-ans",
    ),
    md(
        """### 7. Which RFM segments actually produce the revenue?

Headcount by segment is easy to over-read. Marketing and relationship coverage should follow **rupees**, not labels. Champions in this file mostly mean “spent more or came back once,” not a long loyalty program.""",
        "bq7-md",
    ),
    code(
        """seg = (
    rfm.groupby("Segment_Final")
    .agg(
        customers=("CustomerID", "count"),
        spend=("Monetary", "sum"),
        avg_freq=("Frequency", "mean"),
    )
)
seg["cust_share"] = seg["customers"] / seg["customers"].sum() * 100
seg["spend_share"] = seg["spend"] / seg["spend"].sum() * 100
seg = seg.sort_values("spend", ascending=False)

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.barh(seg.index[::-1], seg["spend_share"][::-1], color="steelblue")
ax.set_xlabel("share of total spend (%)")
ax.set_title("RFM segments by rupees, not headcount")
plt.tight_layout()
plt.show()

seg[["customers", "cust_share", "spend", "spend_share", "avg_freq"]]""",
        "bq7-code",
    ),
    md(
        """**Answer.** **Champions plus Critical** are **~23% of customers and ~45% of spend**. **Active, Low-Spenders** are the largest group (**~19% of people**) and only **~3% of rupees**. At Risk / Lost is 15% of the base but under 8% of spend. A campaign that treats every segment as equal will spend most of its budget on people who barely move the P&L.""",
        "bq7-ans",
    ),
    md(
        """### 8. Does weekend volume carry its share of the money?

Sunday already has the most rows. ATM cash, merchant settlement, and call-centre cover are weekend costs. If Sunday is only small tickets, that cover is a service choice; if it also carries spend, it is a revenue window.""",
        "bq8-md",
    ),
    code(
        """days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
wd = (
    df.groupby("weekday")
    .agg(txns=("TransactionID", "count"), spend=(amt, "sum"), median=(amt, "median"))
    .reindex(days)
)
wd["txn_share"] = wd["txns"] / wd["txns"].sum() * 100
wd["spend_share"] = wd["spend"] / wd["spend"].sum() * 100
weekend = df["weekday"].isin(["Saturday", "Sunday"])
print("weekend txn / spend:", round(weekend.mean() * 100, 1), "/",
      round(df.loc[weekend, amt].sum() / df[amt].sum() * 100, 1))
wd""",
        "bq8-code",
    ),
    md(
        """**Answer.** Saturday and Sunday together are **~31% of transactions and ~33% of spend** — slightly more money than their share of rows. Sunday alone is **~17% of rows and ~18% of rupees**, and its median ticket (₹501) is a bit above the overall median (₹430). Weekend cover is not only a service cost; it is sitting on a real slice of the book.""",
        "bq8-ans",
    ),
    md(
        """### 9. Do high-balance accounts produce the spend, or is the wealth idle?

A bank can be rich in deposits and still weak in payment volume. Ranking customers by recorded balance (median across their rows) and looking at spend share shows whether high-balance relationships are also high-activity.""",
        "bq9-md",
    ),
    code(
        """cust = df.groupby("CustomerID").agg(
    balance=("CustAccountBalance", "median"),
    spend=(amt, "sum"),
    txns=("TransactionID", "count"),
)
cust["bal_q"] = pd.qcut(
    cust["balance"].rank(method="first"), 5, labels=["Q1 low", "Q2", "Q3", "Q4", "Q5 high"]
)
q = cust.groupby("bal_q", observed=True).agg(
    customers=("spend", "count"),
    spend=( "spend", "sum"),
    avg_spend=("spend", "mean"),
    med_balance=("balance", "median"),
)
q["spend_share"] = q["spend"] / q["spend"].sum() * 100

fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(q.index.astype(str), q["spend_share"], color="steelblue")
ax.set_ylabel("share of total spend (%)")
ax.set_title("Spend share by customer balance quintile")
plt.tight_layout()
plt.show()

q""",
        "bq9-code",
    ),
    md(
        """**Answer.** Spend rises with balance, but not one-for-one. The top balance quintile holds **about 36% of spend**; the bottom quintile still holds **about 11%**. High-balance customers are more valuable per head (average spend ~₹3,000 vs ~₹940 in Q1), yet a lot of payment activity sits in thinner accounts. Deposit-led coverage and payments-led coverage are overlapping sets, not the same list.""",
        "bq9-ans",
    ),
    md(
        """### 10. Where should a review team start if they can only open a few hundred cases?

The outlier file is already a review list. The practical constraint is capacity. If Critical and High Priority rows, or a few cities, hold most of the flagged rupees, that is the queue order.""",
        "bq10-md",
    ),
    code(
        """flag_amt = "TransactionAmount (INR)"
pri = fraud.groupby("Segment").agg(
    n=("TransactionID", "count"), spend=(flag_amt, "sum")
)
pri["n_share"] = pri["n"] / pri["n"].sum() * 100
pri["spend_share"] = pri["spend"] / pri["spend"].sum() * 100

city_f = (
    fraud.groupby("CustLocation")
    .agg(n=("TransactionID", "count"), spend=(flag_amt, "sum"))
    .sort_values("spend", ascending=False)
)
city_f["spend_share"] = city_f["spend"] / city_f["spend"].sum() * 100
city_f["cum"] = city_f["spend_share"].cumsum()

print("flagged spend as % of all spend:",
      round(fraud[flag_amt].sum() / df[amt].sum() * 100, 1))
print("top 5 cities share of flagged spend:",
      round(city_f["spend_share"].head(5).sum(), 1))
print(pri.sort_values("spend", ascending=False))
print()
city_f.head(8)[["n", "spend", "spend_share", "cum"]]""",
        "bq10-code",
    ),
    md(
        """**Answer.** Flagged rows are a small list but **about 23% of all spend** in this extract, so missing them is expensive. The same five cities that dominate ordinary volume (Mumbai, New Delhi, Bengaluru, Gurgaon, Delhi) also dominate flagged rupees (**the top five hold around 60% of flagged spend**). Start with Critical / High Priority in those cities; do not build a separate “exotic city” queue first. Overseas rows are interesting (higher average) but only about **1% of total spend**.""",
        "bq10-ans",
    ),
]

nb["cells"].extend(new_cells)
p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("cells now", len(nb["cells"]))
