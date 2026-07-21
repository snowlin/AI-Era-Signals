from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
START_SCRIPT = ROOT / "start.sh"
NVMRC = ROOT / ".nvmrc"


def test_project_pins_node_version_for_local_and_codex_runs():
    assert NVMRC.read_text().strip() == "v22.13.1"


def test_start_script_uses_pinned_nvm_node_version():
    source = START_SCRIPT.read_text()
    assert 'NODE_VERSION_FILE="$SCRIPT_DIR/.nvmrc"' in source
    assert 'REQUIRED_NODE_VERSION="$(cat "$NODE_VERSION_FILE")"' in source
    assert 'nvm use --silent "$REQUIRED_NODE_VERSION"' in source
    assert 'nvm install --silent "$REQUIRED_NODE_VERSION"' in source
    assert 'Required Node.js: $REQUIRED_NODE_VERSION' in source


def test_start_script_clears_next_dev_cache_before_starting_frontend():
    source = START_SCRIPT.read_text()
    assert 'START_CLEAN_FRONTEND_CACHE="${START_CLEAN_FRONTEND_CACHE:-1}"' in source
    assert 'if [ "$START_CLEAN_FRONTEND_CACHE" = "1" ] && [ -d "$FRONTEND_DIR/.next" ]; then' in source
    assert 'rm -rf "$FRONTEND_DIR/.next"' in source
    assert "Clearing frontend .next cache" in source


def test_start_script_can_enable_backend_ollama_debug_mode():
    source = START_SCRIPT.read_text()
    assert 'START_OLLAMA_DEBUG="${START_OLLAMA_DEBUG:-}"' in source
    assert 'START_OLLAMA_STRICT="${START_OLLAMA_STRICT:-}"' in source
    assert 'if [ -n "$START_OLLAMA_DEBUG" ]; then' in source
    assert 'if [ -n "$START_OLLAMA_STRICT" ]; then' in source
    assert 'export BACKEND_RUN_ID="${BACKEND_RUN_ID:-start-$(date +%Y%m%d-%H%M%S)}"' in source
    assert "Ollama debug: enabled" in source
    assert "Ollama debug: controlled by backend .env or environment" in source
