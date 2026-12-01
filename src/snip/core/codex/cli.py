import json
import os
import shutil
import subprocess
import sys
from functools import cache
from pathlib import Path

from snip.core import config
from snip.core.paths import CODEX_HOME

# Keep Codex from flashing a console window when snip++ runs without one.
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


@cache
def executable() -> str | None:
    found = shutil.which("codex")
    if found and sys.platform == "win32":
        # npm installs a codex.cmd shim that goes through cmd.exe and node.
        # Calling the bundled native binary directly is faster and avoids cmd.exe quoting.
        pattern = "node_modules/@openai/codex/node_modules/@openai/codex-win32-*/vendor/*/bin/codex.exe"
        native = next(Path(found).parent.glob(pattern), None)
        if native:
            return str(native)
    return found


def overrides() -> list[str]:
    args = []
    for key, value in _flatten(config.load().get("codex", {})):
        args += ["-c", f"{key}={_toml(value)}"]
    return args


def env() -> dict[str, str]:
    CODEX_HOME.mkdir(exist_ok=True)
    environment = os.environ.copy()
    environment["CODEX_HOME"] = str(CODEX_HOME)
    # Never fall back to pay-per-use API billing; only the ChatGPT login is used.
    environment.pop("OPENAI_API_KEY", None)
    environment.pop("CODEX_API_KEY", None)
    return environment


def command(*args: str) -> list[str]:
    return [executable(), *overrides(), *args]


def run(*args: str, timeout: float = 30) -> subprocess.CompletedProcess:
    return subprocess.run(
        command(*args),
        env=env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=NO_WINDOW,
    )


def popen(*args: str) -> subprocess.Popen:
    return subprocess.Popen(
        command(*args),
        env=env(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=NO_WINDOW,
    )


def _flatten(table: dict, prefix: str = ""):
    for key, value in table.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict) and value:
            yield from _flatten(value, f"{path}.")
        else:
            yield path, value


def _toml(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k} = {_toml(v)}" for k, v in value.items()) + "}"
    raise TypeError(f"Unsupported config value: {value!r}")
