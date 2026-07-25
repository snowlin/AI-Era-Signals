#!/usr/bin/env bash

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BACKEND_VENV="$SCRIPT_DIR/backend/.venv"

if [ -x "$BACKEND_VENV/bin/python" ]; then
    PYTHON_BIN="$BACKEND_VENV/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="python3"
else
    PYTHON_BIN="python"
fi

cd "$SCRIPT_DIR"

echo "========================================="
echo "   AI Era Signals - Daily Fetch & Report "
echo "========================================="

echo "--> 1/3 抓取每日免费 RSS 源与数据..."
"$PYTHON_BIN" "$SCRIPT_DIR/scripts/rss_ingest.py" --free-sources --limit 20 --timeout-seconds 10

echo "--> 2/3 AI 提取核心观点与生成 Resonance Cards..."
"$PYTHON_BIN" "$SCRIPT_DIR/scripts/process_pending_items.py" --limit 50

echo "--> 3/3 生成每日 Markdown 简报..."
"$PYTHON_BIN" "$SCRIPT_DIR/scripts/generate_daily_report.py"

echo "========================================="
echo "   每日抓取与分析流水线执行完毕！ "
echo "========================================="
