import json
import re

from snip.core import config, hotkeys
from snip.core.paths import CONFIG_FILE

DEFAULT = ["ctrl", "shift", "space"]

# The `snip = "..."` line inside [hotkey]; replaced in place so config.toml keeps its comments.
_SNIP_LINE = re.compile(r'(?m)^(\[hotkey\][^\[]*?^snip\s*=\s*)"[^"\n]*"')


def load() -> list[str]:
    text = config.load().get("hotkey", {}).get("snip")
    return hotkeys.parse(text) if text else DEFAULT


def problem(keys: list[str]) -> str | None:
    """Why these keys can't be the hotkey, or None if they're fine."""
    if not 1 <= len(keys) <= hotkeys.MAX_KEYS:
        return f"Press 1-{hotkeys.MAX_KEYS} keys (you pressed {len(keys)})."
    return None


def save(keys: list[str]):
    value = json.dumps(hotkeys.to_text(keys))
    content = CONFIG_FILE.read_text(encoding="utf-8")
    updated, count = _SNIP_LINE.subn(lambda m: m.group(1) + value, content, count=1)
    if not count:
        updated = content.rstrip("\n") + f"\n\n[hotkey]\nsnip = {value}\n"
    CONFIG_FILE.write_text(updated, encoding="utf-8")
