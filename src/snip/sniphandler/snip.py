"""The state of one snip: which part of the screen, what was captured, and its temporary files.

Snip knows nothing about the GUI, clipboard or AI. Logic reads its state and calls its methods;
only Snip creates or deletes its own files, and dispose() removes all of them.
"""

import shutil
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

import mss
import mss.tools

# Every snip's temp folder lives here; anything left over (e.g. after a crash) is removed at startup.
TEMP_ROOT = Path(tempfile.gettempdir()) / "snip++"


@dataclass(frozen=True)
class Region:
    """A rectangle of the screen in physical pixels, on the virtual desktop that spans all monitors."""

    left: int
    top: int
    width: int
    height: int

    def __post_init__(self):
        if self.width <= 0 or self.height <= 0:
            raise ValueError(f"Region must have a positive size, got {self.width}x{self.height}")

    def as_monitor(self) -> dict:
        return {"left": self.left, "top": self.top, "width": self.width, "height": self.height}


@dataclass(frozen=True, eq=False)
class Frame:
    """One image of a region. Pixels are BGRA, 4 bytes each (what mss returns, and QImage.Format_RGB32 reads)."""

    region: Region
    bgra: bytes
    captured_at: float = field(default_factory=time.time)

    @property
    def width(self) -> int:
        return self.region.width

    @property
    def height(self) -> int:
        return self.region.height

    def png(self) -> bytes:
        rgb = bytearray(self.width * self.height * 3)
        rgb[0::3] = self.bgra[2::4]
        rgb[1::3] = self.bgra[1::4]
        rgb[2::3] = self.bgra[0::4]
        return mss.tools.to_png(bytes(rgb), (self.width, self.height))


class SnipState(Enum):
    ACTIVE = "active"
    DISPOSED = "disposed"


class Snip:
    """A region of the live screen plus the frames kept from it. The screen is never frozen:
    grab() looks at the region right now, capture() does the same and keeps the frame."""

    def __init__(self, region: Region):
        self.id = uuid.uuid4().hex
        self.created_at = time.time()
        self.state = SnipState.ACTIVE
        self._region = region
        self._frames: list[Frame] = []
        self._files: dict[int, Path] = {}  # id(frame) -> PNG written for it
        self._folder: Path | None = None

    # --- state for logic to read -------------------------------------------------------------

    @property
    def region(self) -> Region:
        return self._region

    @property
    def frames(self) -> tuple[Frame, ...]:
        return tuple(self._frames)

    @property
    def latest(self) -> Frame | None:
        return self._frames[-1] if self._frames else None

    @property
    def disposed(self) -> bool:
        return self.state is SnipState.DISPOSED

    # --- capturing ---------------------------------------------------------------------------

    def grab(self) -> Frame:
        """The region as it looks right now. Not kept; use it for live views."""
        self._check_active()
        with mss.mss() as screen:  # one per call: mss handles are tied to the thread that made them
            shot = screen.grab(self._region.as_monitor())
        return Frame(self._region, bytes(shot.bgra))

    def capture(self) -> Frame:
        """Grab the region and keep the frame (e.g. page 1, page 2 of the same question)."""
        frame = self.grab()
        self._frames.append(frame)
        return frame

    def move(self, region: Region):
        """Point the snip at a different part of the screen (a pinned frame that was moved or resized)."""
        self._check_active()
        self._region = region

    # --- temporary files ---------------------------------------------------------------------

    @property
    def folder(self) -> Path:
        """This snip's private temp folder, created on first use and deleted by dispose()."""
        self._check_active()
        if self._folder is None:
            self._folder = TEMP_ROOT / self.id
            self._folder.mkdir(parents=True)
        return self._folder

    def file(self, frame: Frame | None = None) -> Path:
        """A PNG of a kept frame (the latest by default), written only when a path is needed."""
        frame = frame or self.latest
        if frame is None or frame not in self._frames:
            raise ValueError("Capture a frame before asking for its file")
        if id(frame) not in self._files:
            path = self.folder / f"{self._frames.index(frame) + 1}.png"  # 1.png = first frame kept
            path.write_bytes(frame.png())
            self._files[id(frame)] = path
        return self._files[id(frame)]

    def files(self) -> list[Path]:
        return [self.file(frame) for frame in self._frames]

    # --- end of life -------------------------------------------------------------------------

    def dispose(self):
        """Delete this snip's files and drop its frames. Safe to call more than once."""
        if self._folder is not None:
            shutil.rmtree(self._folder, ignore_errors=True)
        self._folder = None
        self._frames.clear()
        self._files.clear()
        self.state = SnipState.DISPOSED

    def __enter__(self) -> "Snip":
        return self

    def __exit__(self, *_):
        self.dispose()

    def _check_active(self):
        if self.disposed:
            raise RuntimeError("This snip has been disposed")


def clean_leftovers():
    """Remove temp folders left by snips that were never disposed (crash, power loss). Run at startup."""
    shutil.rmtree(TEMP_ROOT, ignore_errors=True)
