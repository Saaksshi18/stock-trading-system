# AlphaScan — Stock Pattern Trading Signal System

> Predicts **BUY / HOLD / SELL** signals for 20 stocks using sequential pattern mining (Seq2Pat / PrefixSpan) + XGBoost.

---

## Architecture Overview

```
Raw OHLCV (yfinance)
     │
     ▼
Discrete State Sequences  ──►  Sequential Pattern Mining (Seq2Pat)
     │                                      │
     ▼                                      ▼
Technical Indicators          Pattern Feature Flags
     │                                      │
     └──────────────┬───────────────────────┘
                    ▼
            XGBoost Classifier
                    │
         ┌──────────┼──────────┐
         ▼          ▼          ▼
        BUY        HOLD       SELL
```

---

## Folder Structure

```
project-root/
├── data/
│   ├── raw/           ← CSV files per ticker (OHLCV 15-min)
│   ├── processed/     ← Encoded discrete state sequences
│   └── patterns/      ← Mined sequential patterns (JSON)
│
├── backend/
│   ├── __init__.py
│   ├── main.py        ← FastAPI app (5 endpoints)
│   ├── predict.py     ← Full prediction pipeline
│   ├── pattern_mining.py ← Seq2Pat wrapper + PrefixSpan fallback
│   ├── features.py    ← Indicator calc + feature engineering
│   └── model.py       ← XGBoost training + serialisation
│
├── frontend/
│   ├── index.html
│   ├── package.json   ← React + Recharts + Vite
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx            ← Main dashboard
│       ├── main.jsx
│       ├── index.css
│       ├── components/
│       │   ├── SignalBadge.jsx
│       │   ├── ConfidenceBar.jsx
│       │   ├── PatternList.jsx
│       │   └── PriceChart.jsx
│       ├── hooks/
│       │   └── useApi.js
│       └── pages/
│           └── Demo.jsx
│
├── models/
│   ├── model.pkl              ← Trained XGBoost
│   ├── metrics.json           ← Accuracy / F1 / confusion matrix
│   └── feature_importance.csv
│
├── scripts/
│   ├── fetch_data.py          ← Step 1: Download OHLCV CSVs
│   ├── process_data.py        ← Step 2: Build state sequences
│   ├── mine_patterns.py       ← Step 3: Run pattern mining
│   ├── train_model.py         ← Step 4: Train XGBoost
│   └── backtest.py            ← Bonus: Walk-forward backtest
│
├── requirements.txt
└── README.md
```

---

## Quick Start

### 1 — Clone & Install Python Dependencies

```bash
git clone <this-repo>
cd stock-trading-system

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 2 — (Optional) Install Seq2Pat

Seq2Pat provides state-of-the-art sequential pattern mining.
The project runs without it (falls back to built-in PrefixSpan).

```bash
pip install git+https://github.com/fidelity/seq2pat.git
```

### 3 — Fetch Stock Data

Downloads ~3 years of 15-min OHLCV data for 20 tickers into `data/raw/`.

```bash
python scripts/fetch_data.py
```

> **Note:** yfinance limits free intraday history to ~60 days per request.
> The script chunks requests automatically. Full run takes ~5 minutes.

### 4 — Process Data (Build Sequences)

Converts raw prices into discrete state sequences (UP / FLAT / DOWN + RSI / MACD states).

```bash
python scripts/process_data.py
```

### 5 — Mine Patterns

Runs Seq2Pat (or PrefixSpan fallback) on all sequences.
Saves per-ticker and global pattern sets to `data/patterns/`.

```bash
python scripts/mine_patterns.py
```

### 6 — Train the Model

Builds the XGBoost classifier using pattern flags + technical indicators.
Uses walk-forward time-series cross-validation.

```bash
python scripts/train_model.py
```

Output:
```
models/model.pkl
models/metrics.json
models/feature_importance.csv
```

### 7 — Start the Backend

```bash
uvicorn backend.main:app --reload --port 8000
```

Test it:
```bash
curl http://localhost:8000/predict/AAPL
curl http://localhost:8000/stocks
curl http://localhost:8000/patterns/AAPL
curl http://localhost:8000/history/AAPL?bars=50
curl http://localhost:8000/metrics
```

### 8 — Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

---

## API Reference

| Method | Endpoint              | Description                              |
|--------|-----------------------|------------------------------------------|
| GET    | `/stocks`             | List all 20 available tickers            |
| GET    | `/predict/{ticker}`   | Return BUY/HOLD/SELL signal + confidence |
| GET    | `/patterns/{ticker}`  | Return mined sequential patterns         |
| GET    | `/history/{ticker}`   | Return last N OHLCV bars                 |
| GET    | `/metrics`            | Return model evaluation metrics          |
| GET    | `/importance`         | Return top-20 feature importances        |

Query params:
- `/predict/{ticker}?live=true` — fetch fresh data from yfinance
- `/history/{ticker}?bars=200` — control number of bars returned

---

## Signal Definition

| Signal | Condition              |
|--------|------------------------|
| BUY    | Future 2h return > +1% |
| SELL   | Future 2h return < -1% |
| HOLD   | Otherwise              |

---

## Pattern Mining Details

State encoding:
```
Price return > +0.2%  →  UP   (1)
Price return < -0.2%  →  DOWN (-1)
Otherwise             →  FLAT (0)

RSI < 30              →  OVERSOLD   (2)
RSI > 70              →  OVERBOUGHT (3)
Otherwise             →  NEUTRAL    (0)

MACD histogram ≥ 0    →  BULL (1)
MACD histogram < 0    →  BEAR (-1)
```

Example patterns discovered:
```
UP → UP → DOWN         (short-term reversal)
DOWN → DOWN → UP       (bounce setup)
OVERSOLD → UP → UP     (RSI recovery)
UP → FLAT → UP         (consolidation breakout)
```

---

## Backtesting

```bash
python scripts/backtest.py
```

Runs walk-forward simulation on the test split of each ticker.
Saves `models/{ticker}_backtest.png` charts and `models/backtest_summary.csv`.

---

## Model Retraining

To retrain on fresh data:

```bash
python scripts/fetch_data.py    # refresh CSVs
python scripts/process_data.py
python scripts/mine_patterns.py
python scripts/train_model.py
```

Or call the pipeline programmatically:

```python
from scripts.fetch_data   import main as fetch
from scripts.process_data import main as process
from scripts.mine_patterns import main as mine
from scripts.train_model  import main as train

fetch(); process(); mine(); train()
```

---

## Example Output

```json
{
  "ticker":      "AAPL",
  "signal":      "BUY",
  "confidence":  0.7231,
  "probabilities": {
    "SELL": 0.0821,
    "HOLD": 0.1948,
    "BUY":  0.7231
  },
  "latest_close":     189.45,
  "rsi":              42.3,
  "detected_patterns": [[1,1,-1],[1,0,1],[-1,-1,1]],
  "timestamp":    "2024-11-15 14:30:00-05:00"
}
```

---

## Disclaimer

> This system is for **educational and research purposes only**.
> It does not constitute financial advice.
> Past performance is not indicative of future results.
