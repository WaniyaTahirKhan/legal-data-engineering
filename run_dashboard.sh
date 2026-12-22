#!/bin/sh
# Set up, build the warehouse and open the dashboard: sh run_dashboard.sh
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements-dashboard.txt
.venv/bin/python -m python.warehouse.build
.venv/bin/streamlit run dashboard/app.py --server.address localhost --server.showEmailPrompt false --browser.gatherUsageStats false
