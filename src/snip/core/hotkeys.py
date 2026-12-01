"""Global binds of 1-3 keys and/or mouse buttons held together,
e.g. ["ctrl", "shift", "space"], ["f1"], ["a"], ["x1"], ["ctrl", "rmb"].

pynput calls back on its own threads; Qt code should forward callbacks through a Signal.
Scrolling is never part of a bind.
"""

import sys
from collections.abc import Callable

from pynput import keyboard, mouse

MAX_KEYS = 3
MODIFIERS = ("ctrl", "alt", "shift", "cmd")
WINDOWS = sys.platform == "win32"

_MOUSE_NAMES = {"left": "lmb", "right": "rmb", "middle": "mmb"}
_LABELS = {
    "cmd": "Win" if WINDOWS else "Cmd",
    "esc": "Esc",
    "plus": "+",
    "lmb": "LMB",
    "rmb": "RMB",
    "mmb": "Middle",
    "x1": "Mouse 4",
    "x2": "Mouse 5",
}


def key_name(key: keyboard.Key | keyboard.KeyCode | mouse.Button) -> str | None:
    if isinstance(key, mouse.Button):
        # left/right/middle -> lmb/rmb/mmb; side and extra buttons keep pynput's name (x1, x2, button8, ...)
        return None if key.name == "unknown" else _MOUSE_NAMES.get(key.name, key.name)
    if isinstance(key, keyboard.Key):
        for modifier in MODIFIERS:  # ctrl_l / ctrl_r -> ctrl, alt_gr -> alt, ...
            if key.name.startswith(modifier):
                return modifier
        return key.name
    vk = key.vk
    # On Windows, holding Ctrl turns letters into control characters; the virtual key code doesn't change.
    if WINDOWS and vk is not None and (0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A):
        return chr(vk).lower()
    if key.char and key.char.isprintable():
        return "plus" if key.char == "+" else key.char.lower()
    return f"vk{vk}" if vk is not None else None


def normalize(keys: list[str]) -> list[str]:
    """Modifiers first in a fixed order, then the other keys/buttons in the order pressed."""
    return [m for m in MODIFIERS if m in keys] + [k for k in keys if k not in MODIFIERS]


def to_text(keys: list[str]) -> str:
    return "+".join(normalize(keys))


def parse(text: str) -> list[str]:
    return [k for k in text.lower().split("+") if k]


def display(keys: list[str]) -> str:
    return "+".join(_LABELS.get(k, k.upper() if len(k) == 1 else k.replace("_", " ").title()) for k in normalize(keys))


def _listen(on_press: Callable, on_release: Callable) -> list:
    """Starts keyboard and mouse listeners that feed the same press/release callbacks."""
    listeners = [
        keyboard.Listener(on_press=on_press, on_release=on_release),
        mouse.Listener(on_click=lambda x, y, button, pressed: (on_press if pressed else on_release)(button)),
    ]
    for listener in listeners:
        listener.start()
    return listeners


class Recorder:
    """Captures the next keys/buttons pressed together, anywhere on the system, until they're all released."""

    def __init__(self, on_done: Callable[[list[str]], None]):
        self._on_done = on_done
        self._listeners: list = []

    def start(self):
        self.stop()
        self._pressed: set[str] = set()
        self._keys: list[str] = []
        self._listeners = _listen(self._press, self._release)

    def stop(self):
        for listener in self._listeners:
            listener.stop()
        self._listeners = []

    def _press(self, key):
        name = key_name(key)
        if name and name not in self._pressed:
            self._pressed.add(name)
            if name not in self._keys:
                self._keys.append(name)

    def _release(self, key):
        name = key_name(key)
        if name not in self._pressed:
            return  # e.g. the click or Enter that pressed "Change"
        self._pressed.discard(name)
        if not self._pressed:
            self.stop()
            self._on_done(normalize(self._keys))


class HotkeyListener:
    """Calls `on_trigger` once each time exactly these keys/buttons are held together."""

    def __init__(self, keys: list[str], on_trigger: Callable[[], None]):
        self.keys = set(keys)
        self._on_trigger = on_trigger
        self._pressed: set[str] = set()
        self._fired = False
        self._listeners: list = []

    def start(self):
        self._listeners = _listen(self._press, self._release)

    def stop(self):
        for listener in self._listeners:
            listener.stop()
        self._listeners = []

    def set_keys(self, keys: list[str]):
        """Switch to a new bind while running; takes effect on the next press."""
        self.keys = set(keys)
        self._fired = False

    def _press(self, key):
        self._pressed.add(key_name(key))
        if self._pressed == self.keys and not self._fired:  # held keys repeat; fire once per press
            self._fired = True
            self._on_trigger()

    def _release(self, key):
        name = key_name(key)
        self._pressed.discard(name)
        if name in self.keys:
            self._fired = False
