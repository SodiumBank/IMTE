#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "=== Creating Python virtual environment (.venv) ==="
python3 -m venv .venv
source .venv/bin/activate
echo "=== Installing requirements ==="
python -m pip install --upgrade pip
python -m pip install -r requirements_all.txt
echo
echo "[OK] Environment ready. To activate later: source .venv/bin/activate"
echo "You can now run ./run_menu.sh"