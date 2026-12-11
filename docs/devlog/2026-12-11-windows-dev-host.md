# Windows becomes the dev host

**Feature:** #148 (epic #136) · **PR:** #149 · **Date:** 2026-12-11

Development moved from WSL and a remote Linux box to native Windows 11, next to VectorCraft,
Fusion 360 and Carbide Create. This change makes the whole pipeline work there, slicing
included. Linux CI is still the reference, and a `windows-latest` job now runs the same test
suite.

## What changed

- **Line endings.** A new `.gitattributes` stores and checks out text as LF whatever
  `core.autocrlf` says, so a default Windows clone no longer breaks the byte-compared golden
  G-code. Vendor samples (Fusion output, reference G-code, the Fusion tool library) are `-text`
  and keep the CRLF bytes their tool wrote. `git add --renormalize .` gives no diff.
- **Encoding.** Every text read and write names `encoding="utf-8"` (about 200 call sites), and
  `write_text` also passes `newline="\n"`, so G-code and reports are byte-identical on both OSes.
  Ruff's `PLW1514` (a preview rule, enabled alone through `explicit-preview-rules`) guards the
  calls it can type. The CLI switches piped stdout and stderr to UTF-8, because the web job
  runner decodes them as UTF-8 and cp1252 can't encode `→`.
- **`latest` link.** Windows refuses symlinks without Developer Mode (WinError 1314). The
  build dir's `latest` is now a symlink, else a directory junction, else a pointer file, and
  every reader goes through `latest_target` / `follow_latest` / `resolve_build_dir`. The web
  API also stops listing a junction as a second build.
- **Slicer.** `machine.toml` pins the Windows portable zips of OrcaSlicer 2.5.1 and Snapmaker
  Orca 2.4.1 (asset names from `gh release view`). `find_slicer` downloads and unzips them into
  `%USERPROFILE%\.cache\luregen\slicers`. Windows always runs the slicer on the host, with no
  glibc check and no `xvfb-run`; the Docker runtime is refused with a clear message.
- **Web jobs.** Cancel used `os.killpg` and `SIGKILL`, which don't exist on Windows. Jobs
  start in a new process group, cancel ends the whole tree with `taskkill /T /F`, and crash
  exit codes read as `crashed (0xC0000005 access violation)` instead of a bare number
  (`fabcore.exitcodes`).
- **Tests.** Fake slicers are Python scripts behind a `.cmd` or `sh` launcher, links use
  `link_latest` or a junction, and paths are compared as `Path` objects or with `as_posix()`.
  The one test that needs a symlink to a single file skips on Windows when symlinks are
  unavailable (another drops just that case).

## Numbers

| `uv run pytest` on Windows | failed | errors | passed | skipped |
|---|---|---|---|---|
| before, `PYTHONUTF8=1` (web group installed) | 16 | 12 | 412 | |
| before, no UTF-8 mode, web group not installed (API tests skipped) | 30 | 19 | 422 | 8 |
| after, no UTF-8 mode, web group installed | 0 | 0 | 577 | 1 |

**Slicing the same build on both OSes.** A CI job built the sample lure (`striper_175_petg`)
once on Linux and sliced that build folder with OrcaSlicer 2.5.1 on Ubuntu 24.04 and on
Windows:

| | head, Linux | head, Windows | tail, Linux | tail, Windows |
|---|---|---|---|---|
| layers | 254 | 254 | 244 | 244 |
| filament T0 / T1 (g) | 2.29 / 30.82 | 2.29 / 30.82 | 4.06 / 24.17 | 4.06 / 24.17 |
| tool changes | 56 | 56 | 104 | 104 |
| time estimate | 1h 16m 24s | 1h 16m 25s | 1h 28m 52s | 1h 28m 22s |
| thumbnails | 48×48, 300×300 | same | 48×48, 300×300 | same |
| G-code lines | 222 658 | 223 400 | 362 929 | 360 585 |

The config blocks match except `printer_extruder_id` (see the gotcha below). The toolpaths
are not byte-identical: about 3 % of lines (head) and 5 % (tail) differ, mostly in path order
and the last digit of coordinates. Filament, layers, tool changes and features match, and the
time estimates are within 0.6 %.

A local Windows build plus slice of the same variant takes about 3 min 15 s for the build and
16 s for both slices.

## Gotchas

- **OrcaSlicer 2.5.1 for Windows crashes on the U1 profiles.** With a filament loaded, the CLI
  exits with 0xC0000005 and prints nothing. Bisecting the profiles found the trigger:
  `printer_extruder_id` in the flattened machine profile. Any value crashes it, and only
  removing the key helps. `[apps.orca] windows_drop_keys` removes it from temporary profile
  copies at slice time on Windows only. Orca then defaults it to `1,1,1,1`, and a
  single-filament slice is otherwise line-identical. Snapmaker Orca 2.4.1 on Windows doesn't
  crash.
- **The Windows Orca CLI is silent.** It writes nothing to stdout or stderr except for
  `--info`, so the exit code and `result.json` are the only signals.
- **Python hides the crash you wanted.** On Windows, `ctypes.string_at(0)` turns the access
  violation into an `OSError` (exit 1). `faulthandler._read_null()` really crashes (SIGSEGV on
  Linux, 0xC0000005 on Windows). `os.abort()` exits with 0xC0000409 on Windows, not SIGABRT.
- **`os.kill(pid, 0)` on Windows terminates the process** instead of probing it. The tests use
  `tasklist`.
- **The build is not bit-identical across OSes either.** Section volumes agree to 0.0005 cm³,
  but the balance solver converged to a different ballast on Windows (head 52.49 g against
  52.18 g, head CG−CB x 7.13 mm against 7.58 mm). Both meet every balance target.
- **`write_text` without `newline` writes CRLF on Windows.** That's harmless for the machines,
  but it breaks byte-compared golden files and changes file hashes.
