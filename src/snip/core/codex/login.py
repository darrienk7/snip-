import subprocess
import threading
from enum import Enum

from PySide6.QtCore import QObject, Signal

from snip.core.codex import cli


class AuthState(Enum):
    CHATGPT = "chatgpt"          # ready: uses the ChatGPT subscription
    API_KEY = "api_key"          # logged in with an API key: would bill per use
    LOGGED_OUT = "logged_out"
    MISSING = "missing"          # Codex CLI is not installed


def check() -> AuthState:
    if cli.executable() is None:
        return AuthState.MISSING
    result = cli.run("login", "status")
    text = (result.stdout + result.stderr).lower()
    if result.returncode != 0:
        return AuthState.LOGGED_OUT
    if "chatgpt" in text:
        return AuthState.CHATGPT
    if "api key" in text:
        return AuthState.API_KEY
    return AuthState.LOGGED_OUT


class CodexAuth(QObject):
    """Login state for snip++'s own Codex home. Emits `changed` on the Qt thread."""

    changed = Signal(AuthState)

    def __init__(self):
        super().__init__()
        self.state = AuthState.LOGGED_OUT
        self._login: subprocess.Popen | None = None

    @property
    def logging_in(self) -> bool:
        return self._login is not None and self._login.poll() is None

    def refresh(self) -> AuthState:
        self.state = check()
        self.changed.emit(self.state)
        return self.state

    def login(self):
        """Opens the ChatGPT sign-in page in the browser; `changed` fires when it finishes."""
        if self.logging_in or cli.executable() is None:
            return
        self._login = cli.popen("login")
        threading.Thread(target=self._wait_for_login, daemon=True).start()

    def cancel_login(self):
        if self.logging_in:
            self._login.terminate()

    def logout(self):
        cli.run("logout")
        self.refresh()

    def _wait_for_login(self):
        self._login.wait()
        self.refresh()
