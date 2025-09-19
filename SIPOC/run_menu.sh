#!/usr/bin/env bash
cd "$(dirname "$0")"
if [ -f ".venv/bin/activate" ]; then source .venv/bin/activate; fi
while true; do
  echo ""
  echo "==== SIPOC Suite Menu ===="
  echo "1) Launch SIPOC Studio Plus"
  echo "2) Launch SIPOC Studio Lean"
  echo "3) Start Hermes Bridge"
  echo "4) Run File Audit"
  echo "5) Doctor (Environment Check)"
  echo "6) Patch Release"
  echo "0) Exit"
  read -p "Select: " choice
  case "$choice" in
    1) python sipoc_studio_plus.py ;;
    2) python sipoc_studio_lean.py ;;
    3) python hermes_bridge.py --config hermes_config.json ;;
    4) python file_audit.py ;;
    5) python doctor.py ;;
    6) python patch_release.py --bump patch --note "Routine patch" ;;
    0) exit 0 ;;
  esac
done