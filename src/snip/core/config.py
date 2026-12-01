import tomllib

from snip.core.paths import CONFIG_FILE


def load() -> dict:
    with CONFIG_FILE.open("rb") as f:
        return tomllib.load(f)
