"""Manual bind check. Run it, press your snip hotkey, and it prints "Successful: <keys>".
Changing the hotkey in the snip++ window while this runs switches to the new bind right away.

    .venv\\Scripts\\python.exe tests\\test_hotkey.py
"""

import time

from snip.core import hotkeys
from snip.menu import hotkey


def main():
    keys = hotkey.load()
    listener = hotkeys.HotkeyListener(keys, lambda: print(f"Successful: {hotkeys.display(keys)}", flush=True))
    listener.start()
    print(f"Press {hotkeys.display(keys)} anywhere. Ctrl+C here to stop.", flush=True)
    try:
        while True:
            time.sleep(0.5)
            # The app saves new binds to config.toml; follow them like the running app will.
            new_keys = hotkey.load()
            if new_keys != keys:
                keys = new_keys
                listener.set_keys(keys)
                print(f"Bind changed. Press {hotkeys.display(keys)}.", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        listener.stop()


if __name__ == "__main__":
    main()
