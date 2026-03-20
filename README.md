# 🇮🇳 Bharat Invest Pro

## Setup & Run

```bash
pip install -r requirements.txt
streamlit run main.py
```

## Structure
```
investment_app/
├── main.py               ← Main Streamlit app (all tabs)
├── requirements.txt
├── codes.json            ← 10,000 MF codes (from Yahoo Finance)
└── app_package/
    ├── mf_list.txt       ← AMFI watchlist codes
    ├── niftyVSdxy.py
    ├── mutualFund.py
    ├── plot.py
    ├── IndexValuation.py
    ├── screener.py
    └── mean_pValue.py
```

## Features
| Tab | Feature |
|-----|---------|
| 🏠 Home | Nifty 50 vs DXY / Gold with correlation |
| 📈 Index Valuation | PE, PBV, Div Yield from Screener.in |
| 🧾 Stock Fundamental | Ratios + rolling p-value chart |
| 🔍 Stock P-Value Screener | Date-wise signals for last 1 year |
| 💰 MF Analyser | NAV chart, returns, rolling p-value |
| 📊 MF P-Value Scanner | Date-wise MF signals from codes.json |

## MF Data Sources
- **codes.json** → yfinance `{code}.BO` tickers
- **mf_list.txt** → mftool with AMFI scheme codes (e.g., 120828)
