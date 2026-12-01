from pathlib import Path

# src/snip/core/paths.py -> project root
ROOT = Path(__file__).resolve().parents[3]

CONFIG_FILE = ROOT / "config.toml"

# Codex runs with its own home folder so the user's global ~/.codex
# (MCP servers, plugins, skills, memories, AGENTS.md) is never loaded.
CODEX_HOME = ROOT / ".codex"
