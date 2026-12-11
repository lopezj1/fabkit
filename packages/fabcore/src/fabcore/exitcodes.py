"""Describe how a child process ended, on POSIX and Windows (#148).

POSIX reports a crash as a negative return code (-11 = killed by SIGSEGV). Windows has no
signals: a crash ends the process with an NTSTATUS exit code (0xC0000005 = access violation,
0xC0000409 = fail-fast, which is what abort() becomes).
"""

import signal

NTSTATUS = {
    0xC0000005: "access violation",
    0xC00000FD: "stack overflow",
    0xC0000374: "heap corruption",
    0xC0000409: "fail-fast / abort",
}


def crash_reason(code: int | None) -> str | None:
    """`SIGSEGV`, `0xC0000005 access violation`, …; None when the process exited normally."""
    if code is None:
        return None
    if code < 0:
        try:
            return signal.Signals(-code).name
        except ValueError:
            return f"signal {-code}"
    if code >= 0xC0000000:
        return f"0x{code:08X} {NTSTATUS.get(code, 'unhandled exception')}"
    return None
