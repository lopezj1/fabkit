# lure-generator becomes fabkit, and `lure` becomes `fab`

**Feature:** #137 (epic #136) · **PR:** #150 · **Date:** 2026-12-11

The repo stopped being only a lure generator when the knowledge base (#138), the shared
`fabcore` package (#139) and the Windows dev host (#148) landed. This change renames it to
**fabkit** and gives it a CLI that has room for more workflows than lures. Nothing about what
the pipeline produces changed: the golden G-code tests pass byte for byte.

## What changed

- **CLI `fab`.** Shop-level commands sit at the top, and each workflow is a sub-command group:

  | Before | After |
  |---|---|
  | `lure build <variant>` | `fab lure build <variant>` |
  | `lure check <build>` | `fab lure check <build>` |
  | `lure profile <photo>` | `fab lure profile <photo>` |
  | `lure fab <build> --format print\|cnc` | `fab make <build> --format print\|cnc` |
  | `lure serve`, `toolpath`, `analyze-gcode`, `sync-profiles` | `fab serve`, … (same names) |

  `fab make` avoids `fab fab`, and it reads only a build folder, so later workflows (edge-lit
  acrylic, #143/#144) can reuse the verb. `fab --help` lists the workflows in their own panel.
- **Self-registering commands, now grouped.** A command module with `GROUP = "lure"` lands under
  `fab lure`; one without lands at the top. Other workflow packages plug in a group through
  the `fabkit.workflows` entry point, so adding the edge-lit workflow won't touch `cli.py`.
- **`lure` shim.** `lure …` still works for one release. It rewrites the arguments
  (`build|check|profile` → `lure …`, `fab` → `make`, root options such as `--progress json`
  stay in front), prints `lure is deprecated …; use: fab …` on stderr and runs `fab`.
- **Environment variables** are `FABKIT_*` (`FABKIT_SLICER`, `FABKIT_SLICER_RUNTIME`,
  `FABKIT_PROGRESS`, `FABKIT_GIT_SHA`/`_DIRTY`, `FABKIT_JOB_CONCURRENCY`, `FABKIT_PORT`), read
  through the new `fabcore.env.get`, which falls back to the old `LUREGEN_*` name.
- **Web app and job runner.** The title and header say fabkit; the OpenAPI title is `fabkit`.
  Jobs still spawn `python -m luregen --progress json …`, which now runs `fab`, with the new
  argument shapes (`lure build …`, `make …`). The jobs panel shows them as `fab lure build …`.
- **Docker.** Image `fabkit`, compose project and service `fabkit`, container user `fabkit`.
  `docs/deploy.md` has the one-time `docker compose -p luregen down` to retire the old project.
- **Docs.** The README now opens with what fabkit is (knowledge base, shared core, workflows)
  and keeps the lure workflow as its first section. `CLAUDE.md`, the deploy guide and every
  docstring and UI hint use the new commands.

## What stayed

- The Python package names `luregen` and `fabcore`, and the folder
  `packages/workflows/lure/`. The issue allows keeping `luregen` importable, and renaming it
  now would touch every import for no gain. The `fab` CLI lives in `luregen.cli` until a second
  workflow needs its own package; then it moves to a small CLI package.
- The `; LUREGEN_PAUSE` marker in print G-code: it is output format, and the golden and
  print tests compare it.
- The slicer cache `~/.cache/luregen/slicers`, so nobody downloads 200 MB again.
- The build folder layout (`<build>/fab/print`, `<build>/fab/cnc`).
- `web/package.json`'s package name: npm files only change in infra PRs.

## Gotchas

- `uv lock` from uv 0.13 rewrites the lockfile as revision 5, which the uv 0.10.4 in the
  Docker image may not read. The lock was regenerated with `uvx uv@0.10.4 lock`: the diff is
  only the workspace root's rename.
- Compose nests the port default as `${FABKIT_PORT:-${LUREGEN_PORT:-8000}}`.
- `gh api` commands in `CLAUDE.md` use `repos/{owner}/{repo}/…`, which `gh` fills in from the
  git remote, so they work before and after the GitHub repository rename.
