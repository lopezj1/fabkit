"""Machine-readable progress for job runners (`fab --progress json …`).

With `FABKIT_PROGRESS=1` (or the old `LUREGEN_PROGRESS=1`, see `fabcore.env`), commands
print one-line JSON events to stderr:

    @@progress {"stage": "envelope", "frac": 0.5, "msg": "lofting"}
    @@result {"build_dir": "builds/glide/v/20260101-120000-abc1234"}

Without it, both functions are no-ops, so commands can call them unconditionally.
"""

import json
import sys
from pathlib import PurePath
from typing import Any

from fabcore import env

ENV = env.name("PROGRESS")
PROGRESS_PREFIX = "@@progress "
RESULT_PREFIX = "@@result "


def enabled() -> bool:
    return env.get("PROGRESS") == "1"


def _plain(value: Any) -> str:
    # Paths always with `/` (Windows accepts them too), so results read the same on every OS.
    return value.as_posix() if isinstance(value, PurePath) else str(value)


def _emit(prefix: str, data: dict[str, Any]) -> None:
    if enabled():
        print(prefix + json.dumps(data, default=_plain), file=sys.stderr, flush=True)


def emit(stage: str, frac: float | None = None, msg: str = "") -> None:
    """Report progress of `stage`; `frac` is 0–1 within the stage, or None if unknown."""
    _emit(PROGRESS_PREFIX, {"stage": stage, "frac": frac, "msg": msg})


def result(**data: Any) -> None:
    """Report the command's final machine-readable result (paths become `/`-separated)."""
    _emit(RESULT_PREFIX, data)
