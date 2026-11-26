# Bank transaction analysis

This project looks at a public set of Indian bank transactions from August to October 2016 (about one million rows). It covers three questions:

- Who spends, and how much?
- Do customers come back in this short window?
- Which payments look unusual compared with the rest?

The full analysis is in `notebook/`. The tables it uses and produces are in `data/`. `dashboard.py` shows the same results as charts, without scrolling the notebook.

## Files

```
data/          original file and the tables from cleaning, RFM, and the other steps
notebook/      analysis notebook
dashboard.py   charts for the main results
```

| file | what it contains |
|---|---|
| `bank_customer_transactions.csv` | original data, about 1.05 million rows |
| `cleaned_dataset.csv` | incomplete rows removed, dates parsed, age added |
| `customer_agg.csv` | one row per customer |
| `RFM.csv` | recency, frequency, and monetary score for each customer |
| `foreign_customer_dataset.csv` | transactions in cities outside India |
| `fraud_dataset.csv` | unusual amounts (statistical outliers, not confirmed fraud) |
| `customers.csv`, `transactions.csv` | 1,000-row samples of the original data |

## Run

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

jupyter notebook notebook/bank-transaction-analysis-project.ipynb
```

If pandas or numpy crash on import, the kernel is probably the free-threaded `python3.13t` build. Use a normal Python 3.11 or 3.12 install.

Dashboard (from the project root):

```bash
streamlit run dashboard.py
```
