#!/bin/sh
# Rebuild dashboard.html and pack the project into DataAnalyzer.zip (next to this script).
set -e
cd "$(dirname "$0")"
python3 analyze.py
rm -f DataAnalyzer.zip
cd ..
zip -r -X "DataAnalyzer/DataAnalyzer.zip" \
  DataAnalyzer/dashboard.html DataAnalyzer/dashboard.template.html DataAnalyzer/analyze.py \
  DataAnalyzer/build-zip.sh DataAnalyzer/README.md DataAnalyzer/lib DataAnalyzer/data DataAnalyzer/tools \
  -x '*/__pycache__/*' '*.DS_Store'
echo "== Wrote DataAnalyzer/DataAnalyzer.zip"
