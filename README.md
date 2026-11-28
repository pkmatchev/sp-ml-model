# S&P ML Model

Predicting which companies S&P adds to its indexes, and trading on it. Moved here from
`~/Documents/PlanetFinders` on 2026-11-27; it shares no code with the planet-finding project.

| Folder | What's in it |
|---|---|
| `sp500_model/` | Data pipeline, models, backtest, factor regressions and charts. Its `README.md` has all results. |
| `sp500_criteria/` | S&P 500 eligibility rules 2006–2026 (`sp500_rules.py` is used by the model). |
| `index_criteria/` | Rules for other indexes (Nasdaq-100, Russell 2000, sector/industry SPDRs, VanEck, iShares). |
| `.venv/` | Python environment (rebuild with `python3 -m venv .venv && .venv/bin/pip install -r sp500_model/requirements.txt`). |
| `py` | Runs the project's Python with the library path XGBoost needs on this Mac. |

Run any script from this folder, for example:

    ./py sp500_model/backtest/run_backtest.py
    ./py sp500_model/backtest/factor_regression.py

## Sharing

- **GitHub (private):** `pkmatchev/sp-ml-model`. Raw downloads, Yahoo prices, `.venv/` and `runs/` are left out (see `.gitignore`); everything else, including the processed data the model trains on, is in the repo.
- **Colab:** `notebooks/colab_quickstart.ipynb` retrains the model, downloads prices, reruns the backtest and factor regression, and shows the charts. Open it from GitHub in Colab (File → Open notebook → GitHub); the first cell explains the one-time token setup.
- **Results only:** the online dashboard, shared from its Share menu.
