# Bank transaction analysis

I used an Indian bank's transaction dump (Aug–Oct 2016) to see how people spend, who comes back, and which payments look off.

Most of the work is in the notebook. There's a Streamlit page if you want to click around instead of scrolling cells.

## Data

| file | what it is |
|---|---|
| `bank_customer_transactions.csv` | original file, ~1.05M rows |
| `cleaned_dataset.csv` | after I dropped broken rows and parsed dates/age |
| `customer_agg.csv` | one row per customer |
| `RFM.csv` | recency / frequency / monetary segments |
| `foreign_customer_dataset.csv` | locations outside India |
| `fraud_dataset.csv` | transactions I scored as unusual |
| `customers.csv`, `transactions.csv` | small 1k samples I used while figuring out columns |

## What I looked at

- missing values, weird date/time formats, gender codes
- spend by city, age, gender, hour
- RFM segments (a lot of people only show up once)
- overseas locations (Dubai etc. spend more per txn)
- high-risk looking payments (not labelled fraud, just outliers)

## Run it

```bash
pip install -r requirements.txt
jupyter notebook bank-transaction-analysis-project.ipynb
```

Dashboard:

```bash
streamlit run dashboard.py
```

The big CSVs need to be in this folder.
