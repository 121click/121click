#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

echo "[1/3] Python 확인"
"$PYTHON_BIN" --version

echo "[2/3] 테스트 실행"
"$PYTHON_BIN" -m unittest discover -s tests -v

echo "[3/3] 웹 서버 시작"
echo "접속 주소: http://127.0.0.1:8000"
exec "$PYTHON_BIN" web_app.py
