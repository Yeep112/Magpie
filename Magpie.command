#!/bin/bash
# Magpie desktop app (Mac). Double-click to open.
# First run installs the download engines (yt-dlp, gallery-dl).
cd "$(dirname "$0")"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
PY=""
for c in python3 /usr/local/bin/python3 /opt/homebrew/bin/python3 "$HOME/anaconda3/bin/python"; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c "import tkinter" >/dev/null 2>&1; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then echo "[ERROR] Need a Python with tkinter (python.org or Anaconda)."; read -r -p "Press Enter"; exit 1; fi
"$PY" run.py launch
