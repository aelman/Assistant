#!/usr/bin/env bash
set -euo pipefail

echo "=== Personal Assistant Setup ==="

PROJ_DIR="$(cd "$(dirname "$0")/.." && pwd)"
VENV_DIR="$PROJ_DIR/.venv"

# 1. Create virtual environment
if [ ! -d "$VENV_DIR" ]; then
    echo "[1/4] Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
else
    echo "[1/4] Virtual environment already exists."
fi
source "$VENV_DIR/bin/activate"

# 2. Install Python dependencies
echo "[2/4] Installing Python dependencies..."
pip install -e "$PROJ_DIR"

# 3. Install Ollama if missing
if ! command -v ollama &>/dev/null; then
    echo "[3/4] Installing Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
else
    echo "[3/4] Ollama already installed."
fi

# 4. Pull the model
echo "[4/4] Pulling Phi-3 Mini model..."
ollama pull phi3:mini

echo ""
echo "=== Setup complete! ==="
echo "To run: source .venv/bin/activate && python -m assistant"
echo "Or:     ./scripts/run.sh"
