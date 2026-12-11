"""Fake executables for tests, on POSIX and Windows (#148).

`python_launcher` writes `code` to a script and returns something `subprocess` can run with
arguments: a `#!/bin/sh` wrapper on POSIX, a `.cmd` wrapper on Windows (CreateProcess runs
neither shell scripts nor `.py` files directly).
"""

import sys
from pathlib import Path


def python_launcher(folder: Path, name: str, code: str) -> Path:
    script = folder / f"{name}.py"
    script.write_text(code, encoding="utf-8", newline="\n")
    if sys.platform == "win32":
        launcher = folder / f"{name}.cmd"
        launcher.write_text(f'@"{sys.executable}" "{script}" %*\r\n', encoding="utf-8", newline="")
        return launcher
    launcher = folder / name
    launcher.write_text(
        f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', encoding="utf-8", newline="\n"
    )
    launcher.chmod(0o755)
    return launcher
