#!/bin/zsh
# Runs the project's Python (.venv) with the library path XGBoost needs on this Mac.
# Usage (from anywhere):  "~/Documents/S&P ML Model/py" sp500_model/eval_rolling.py
HERE="${0:A:h}"
export DYLD_FALLBACK_LIBRARY_PATH="$(echo "$HERE"/.venv/lib/python3*/site-packages/sklearn/.dylibs)"
cd "$HERE" && exec "$HERE/.venv/bin/python" "$@"
