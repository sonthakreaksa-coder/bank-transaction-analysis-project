from pathlib import Path
import pandas as pd

DATA = Path("data")
amt = "TransactionAmount (INR)"
df = pd.read_csv(DATA / "cleaned_dataset.csv", parse_dates=["TransactionDate"], usecols=[
    "TransactionID", "CustomerID", "CustGender", "CustLocation",
    "CustAccountBalance", "TransactionDate", "TransactionTime", amt, "Age",
])
df["hour"] = pd.to_datetime(df["TransactionTime"], format="%H:%M:%S", errors="coerce").dt.hour
df["weekday"] = df["TransactionDate"].dt.day_name()
agg = pd.read_csv(DATA / "customer_agg.csv")
rfm = pd.read_csv(DATA / "RFM.csv")
fraud = pd.read_csv(DATA / "fraud_dataset.csv")
foreign = pd.read_csv(DATA / "foreign_customer_dataset.csv")

print("=== Q5 hours large vs small ===")
large = df[amt] >= 10000
by_h = df.groupby("hour").agg(txns=("TransactionID", "count"), spend=(amt, "sum"))
by_h["large_txns"] = df.loc[large].groupby("hour").size()
by_h["large_share"] = by_h["large_txns"] / by_h["txns"] * 100
by_h["spend_share"] = by_h["spend"] / by_h["spend"].sum() * 100
by_h["txn_share"] = by_h["txns"] / by_h["txns"].sum() * 100
print(by_h[["txn_share", "spend_share", "large_share"]].round(1).to_string())
night = df["hour"].isin([0, 1, 2, 3, 4, 5])
print("night txn share", round(night.mean()*100, 1))
print("night spend share", round(df.loc[night, amt].sum() / df[amt].sum()*100, 1))
print("evening 19-21 txn", round(df["hour"].isin([19,20,21]).mean()*100,1))
print("evening 19-21 spend", round(df.loc[df["hour"].isin([19,20,21]), amt].sum()/df[amt].sum()*100,1))

print("\n=== Q6 amount vs balance ===")
bal = df["CustAccountBalance"].fillna(0)
ratio = df[amt] / bal.replace(0, pd.NA)
print("amount > balance", round((df[amt] > bal).mean()*100, 1), "% of txns")
print("spend in those", round(df.loc[df[amt] > bal, amt].sum() / df[amt].sum()*100, 1))
print("amount > 50% balance", round((df[amt] > 0.5 * bal).mean()*100, 1))
print("zero/neg balance", int((bal <= 0).sum()), round((bal<=0).mean()*100,2))
print("median ratio", float(ratio.median()))

print("\n=== Q7 RFM spend ===")
# join monetary
print(rfm.columns.tolist())
print(agg.columns.tolist())
seg = rfm.merge(agg[["CustomerID", "total_spent", "txn_count"]], on="CustomerID", how="left", suffixes=("", "_agg"))
print(seg.head(2))
g = seg.groupby("Segment_Final").agg(n=("CustomerID","count"), spend=("Monetary","sum"), freq=("Frequency","mean"))
g["cust_share"] = g["n"]/g["n"].sum()*100
g["spend_share"] = g["spend"]/g["spend"].sum()*100
print(g.sort_values("spend", ascending=False).round(1).to_string())

print("\n=== Q8 fraud cities vs volume ===")
top_vol = df["CustLocation"].value_counts().head(10)
print("top volume cities share of txns", round(df["CustLocation"].isin(top_vol.index).mean()*100,1))
print("flagged in top 10 volume cities", round(fraud["CustLocation"].isin(top_vol.index).mean()*100,1))
print("flagged spend share of total", round(fraud[amt].sum()/df[amt].sum()*100,1))
fcity = fraud.groupby("CustLocation").agg(n=("TransactionID","count"), spend=(amt,"sum")).sort_values("spend", ascending=False)
print(fcity.head(8))
print("top 10 flagged cities spend of flagged", round(fcity["spend"].head(10).sum()/fcity["spend"].sum()*100,1))

print("\n=== Q9 weekday vs weekend spend ===")
weekend = df["weekday"].isin(["Saturday", "Sunday"])
print("weekend txn", round(weekend.mean()*100,1), "spend", round(df.loc[weekend, amt].sum()/df[amt].sum()*100,1))
print("Sunday txn", round((df["weekday"]=="Sunday").mean()*100,1), "spend", round(df.loc[df["weekday"]=="Sunday", amt].sum()/df[amt].sum()*100,1))
print("Sunday median", df.loc[df["weekday"]=="Sunday", amt].median(), "overall median", df[amt].median())

print("\n=== Q10 high balance idle? ===")
cust = df.groupby("CustomerID").agg(balance=("CustAccountBalance","median"), spend=(amt,"sum"), n=("TransactionID","count"))
cust["bal_q"] = pd.qcut(cust["balance"].rank(method="first"), 5, labels=["Q1 low","Q2","Q3","Q4","Q5 high"])
g2 = cust.groupby("bal_q", observed=True).agg(n=("spend","count"), spend=("spend","sum"), avg_spend=("spend","mean"), med_bal=("balance","median"))
g2["spend_share"]=g2["spend"]/g2["spend"].sum()*100
print(g2.round(1).to_string())

print("\n=== overseas spend share ===")
print(len(foreign), round(foreign[amt].sum()/df[amt].sum()*100,2))
