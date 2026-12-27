#!/usr/bin/env bash
set -euo pipefail

# CampusIQ single-command launcher for macOS.
# Starts the FastAPI backend (127.0.0.1:8000) and Streamlit frontend (127.0.0.1:8501).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d ".venv" ]; then
  echo "ERROR: Virtual environment .venv not found. Create it with:"
  echo "  python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

source .venv/bin/activate

echo "Starting CampusIQ FastAPI backend on http://127.0.0.1:8000 ..."
python -m app.main &
BACKEND_PID=$!

cleanup() {
  echo ""
  echo "Stopping CampusIQ backend (PID $BACKEND_PID)..."
  kill "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Wait briefly for backend readiness
for i in {1..30}; do
  if curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then
    echo "Backend is ready."
    break
  fi
  sleep 1
done

echo "Starting CampusIQ Streamlit UI on http://127.0.0.1:8501 ..."
streamlit run app/frontend.py --server.address 127.0.0.1 --server.port 8501 --theme.base light
