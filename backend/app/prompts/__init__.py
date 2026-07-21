from pathlib import Path

PROMPTS_DIR = Path(__file__).parent


def _load_prompt(filename: str) -> str:
    path = PROMPTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8").strip()


THOUGHT_AGENT_INSTRUCTIONS = _load_prompt("thought_agent.txt")
INSIGHT_AGENT_INSTRUCTIONS = _load_prompt("insight_agent.txt")
SCORE_AGENT_INSTRUCTIONS = _load_prompt("score_agent.txt")
