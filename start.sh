#!/usr/bin/env bash

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"
BACKEND_VENV="$BACKEND_DIR/.venv"
BACKEND_PYTHON="$BACKEND_VENV/bin/python"
BUNDLED_NODE="/Users/lingxr/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node"
NODE_VERSION_FILE="$SCRIPT_DIR/.nvmrc"
REQUIRED_NODE_VERSION="$(cat "$NODE_VERSION_FILE")"
START_RELOAD="${START_RELOAD:-0}"
START_CLEAN_FRONTEND_CACHE="${START_CLEAN_FRONTEND_CACHE:-1}"
START_OLLAMA_DEBUG="${START_OLLAMA_DEBUG:-}"
START_OLLAMA_STRICT="${START_OLLAMA_STRICT:-}"

load_nvm() {
    export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
    if [ ! -s "$NVM_DIR/nvm.sh" ]; then
        export NVM_DIR="$HOME/.nvm"
    fi
    if [ -s "$NVM_DIR/nvm.sh" ]; then
        # GUI-launched shells do not always read .zshrc/.bashrc, so load nvm here.
        # This keeps right-click runs aligned with the user's normal terminal Node.
        # shellcheck source=/dev/null
        . "$NVM_DIR/nvm.sh"
        if command -v nvm >/dev/null 2>&1; then
            nvm use --silent "$REQUIRED_NODE_VERSION" >/dev/null 2>&1 \
                || nvm install --silent "$REQUIRED_NODE_VERSION" >/dev/null 2>&1
            NVM_NODE="$(nvm which "$REQUIRED_NODE_VERSION" 2>/dev/null || true)"
            if [ -n "$NVM_NODE" ] && [ -x "$NVM_NODE" ]; then
                export PATH="$(dirname "$NVM_NODE"):$PATH"
                hash -r 2>/dev/null || true
            fi
        fi
    fi
}

find_command() {
    local command_name="$1"
    if command -v "$command_name" >/dev/null 2>&1; then
        command -v "$command_name"
        return 0
    fi
    return 1
}

find_node() {
    if find_command node; then
        return 0
    fi
    if [ -x "$BUNDLED_NODE" ]; then
        echo "$BUNDLED_NODE"
        return 0
    fi
    return 1
}

find_npm() {
    if find_command npm; then
        return 0
    fi
    for candidate in \
        "/opt/homebrew/bin/npm" \
        "/usr/local/bin/npm" \
        "$HOME/.nvm/current/bin/npm"; do
        if [ -x "$candidate" ]; then
            echo "$candidate"
            return 0
        fi
    done
    return 1
}

load_nvm

NODE_BIN="$(find_node || true)"
NPM_BIN="$(find_npm || true)"

echo "========================================="
echo "   AI Era Signals - Universal Launcher   "
echo "========================================="

echo "--> Checking Backend Environment..."
cd "$BACKEND_DIR"
if [ ! -d "$BACKEND_VENV" ]; then
    echo "    Python virtual environment (.venv) not found. Creating it..."
    python3 -m venv .venv
    echo "    Installing backend packages..."
    "$BACKEND_PYTHON" -m pip install -e ".[dev]"
else
    echo "    Python virtual environment (.venv) exists."
fi
cd "$SCRIPT_DIR"

echo "--> Checking Frontend Environment..."
if [ -z "$NODE_BIN" ]; then
    echo "    Node.js was not found. Install Node.js or add it to PATH, then run this script again."
    exit 1
fi
NODE_VERSION="$("$NODE_BIN" -v 2>/dev/null || true)"
if [ "$NODE_VERSION" != "$REQUIRED_NODE_VERSION" ]; then
    echo "    Required Node.js: $REQUIRED_NODE_VERSION"
    echo "    Current Node.js: ${NODE_VERSION:-not found}"
    echo "    Install it with: source \"$HOME/.nvm/nvm.sh\" && nvm install $REQUIRED_NODE_VERSION"
    exit 1
fi
echo "    Using Node.js: $NODE_BIN"
echo "    Required Node.js: $REQUIRED_NODE_VERSION"

cd "$FRONTEND_DIR"
if [ ! -d "node_modules" ]; then
    if [ -z "$NPM_BIN" ]; then
        echo "    frontend/node_modules is missing, and npm was not found."
        echo "    Open a normal terminal with Node.js installed and run: cd \"$FRONTEND_DIR\" && npm install"
        exit 1
    fi
    echo "    frontend/node_modules not found. Installing node packages..."
    "$NPM_BIN" install
else
    echo "    frontend/node_modules exists."
fi
cd "$SCRIPT_DIR"

if [ "$START_CLEAN_FRONTEND_CACHE" = "1" ] && [ -d "$FRONTEND_DIR/.next" ]; then
    echo "    Clearing frontend .next cache to avoid stale Next.js webpack chunks..."
    rm -rf "$FRONTEND_DIR/.next"
fi

echo "--> Starting Backend (FastAPI) and Frontend (Next.js)..."

if [ -n "$START_OLLAMA_DEBUG" ]; then
    export BACKEND_OLLAMA_DEBUG="$START_OLLAMA_DEBUG"
fi
if [ -n "$START_OLLAMA_STRICT" ]; then
    export BACKEND_OLLAMA_STRICT="$START_OLLAMA_STRICT"
fi
if [ "$START_OLLAMA_DEBUG" = "1" ]; then
    export BACKEND_RUN_ID="${BACKEND_RUN_ID:-start-$(date +%Y%m%d-%H%M%S)}"
    echo "    Ollama debug: enabled (run_id=$BACKEND_RUN_ID)"
    if [ "$START_OLLAMA_STRICT" = "1" ]; then
        echo "    Ollama strict: enabled (backend will fail instead of using fallback)"
    else
        echo "    Ollama strict: disabled (backend may use fallback on model errors)"
    fi
else
    echo "    Ollama debug: controlled by backend .env or environment"
fi

cleanup() {
    echo ""
    echo "--> Stopping servers..."
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null || true
    fi
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null || true
    fi
    echo "    Servers stopped."
    exit 0
}

trap cleanup SIGINT SIGTERM

cd "$BACKEND_DIR"
BACKEND_ARGS=( -m uvicorn app.main:app --host 127.0.0.1 --port 8000 )
if [ "$START_RELOAD" = "1" ]; then
    BACKEND_ARGS+=( --reload )
fi
"$BACKEND_PYTHON" "${BACKEND_ARGS[@]}" &
BACKEND_PID=$!
echo "    FastAPI running with PID: $BACKEND_PID"
cd "$SCRIPT_DIR"

cd "$FRONTEND_DIR"
"$NODE_BIN" "$FRONTEND_DIR/node_modules/next/dist/bin/next" dev --hostname 127.0.0.1 --port 3000 &
FRONTEND_PID=$!
echo "    Next.js running with PID: $FRONTEND_PID"
cd "$SCRIPT_DIR"

echo "========================================="
echo "   Both servers are starting up!"
echo "   - Backend: http://localhost:8000"
echo "   - Frontend: http://localhost:3000"
echo "   Press Ctrl+C to stop both servers."
if [ "$START_RELOAD" != "1" ]; then
    echo "   Tip: run START_RELOAD=1 ./start.sh to enable backend reload."
fi
echo "========================================="

wait $BACKEND_PID $FRONTEND_PID
