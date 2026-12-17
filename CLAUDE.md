# fabkit

Shop monorepo (renamed from lure-generator in #137) that turns models into machine-ready output for a Snapmaker U1 and a Shapeoko 3 XXL: a knowledge base (`kb/`), one source of truth for machine and material data (`spec/`), a shared fabrication core (`packages/fabcore`) and modeling workflows (`packages/workflows/*`) that produce the parts.

**Framing (#154):** fabkit is the **making** layer (parts + material + machine → checked G-code); a workflow is the **modeling** layer (lure: image + spec → balanced parts, #1). Anything that changes a part's geometry or mass is modeling; how to cut or print a given geometry is making. Art preprocessing (art → SVG through VectorCraft) is a separate Claude Code plugin, [lopezj1/art-to-cnc](https://github.com/lopezj1/art-to-cnc). Checks and lookups here are deterministic CLI commands with reports (`fab verify`, later `fab feeds`), not Claude Code skills; this repo ships no plugin. The CLI is `fab`: shop-level commands at the top (`make`, `serve`, `toolpath`, `verify`, `analyze-gcode`, `sync-profiles`) and one sub-command group per workflow (`fab lure …`). The deprecated `lure` command forwards to `fab` for one release.

The one active workflow, lures: config-driven pipeline: profile image + TOML spec → balanced lure CAD (build123d) → G-code for a Snapmaker U1 (OrcaSlicer CLI) or a Shapeoko 3 XXL (Carbide Motion, GRBL 1.1 fork). First family: two-section glide bait.

A local web app (`fab serve`) edits configs, shows the model with sections, previews print and CNC G-code and runs jobs on top of the same pipeline.

**The plan lives in GitHub issues, not in files.** The open epics are the roadmaps: #154 (fabkit: any model → machine-ready) and #1 (lure modeling). #136 (the monorepo restructure) and #54 (web app v1) are closed. Read the relevant epic and the active feature before starting work. Don't recreate a PLAN.md.

## Architecture rules

- **`spec/` is data, `packages/` is behavior.** Anything tuned between builds (dimensions, weights, densities, targets, machines, tools, feeds) is TOML/CSV/JSON in `spec/`. Python only knows how to build a lure family or drive a machine type.
  - `spec/designs/<family>/{family.toml, profiles/, variants/}`: a variant is a buildable config.
  - `spec/machines/<machine>/` (printers and routers; a router has `post.toml`): machine.toml, flattened slicer profiles or post.toml/tools/feeds, `reference/` sample G-code. Resolve folders through `fabcore.config.machines`, which still accepts the old `spec/printers/` and `spec/routers/` paths.
  - `kb/` is the knowledge base (Markdown). Every machine/tool/feed number in it has one value in `spec/` with a provenance comment; `kb/README.md` lists which `spec/` keys each page backs and the reconciled conflicts.
  - `spec/hardware/*.toml` (measured [min, max] masses, referenced by id), `spec/materials.toml`.
- **Config layering:** `spec/designs/_common.toml` ← `family.toml` ← variant ← CLI `--set a.b=c`. Every build writes `resolved.toml`.
- **uv workspace (#139):** the root `pyproject.toml` is a virtual workspace root (tool config, dependency groups); members live under `packages/`.
  - `packages/fabcore/` (`fabcore`): the machine-independent core, light deps only (numpy, scipy, pydantic, tomli-w): `config/` (layering, overrides, catalogs), `units`, `progress`, `fab/gcode`, `fab/router/{ir,post,post_config,feeds,verify,sim,heightmap,analyze}`, `viewer/{toolpath,binfmt}`, `report/build_dir` (stamps). It never imports a workflow; `tests/unit/test_fabcore_isolation.py` enforces it. Contracts are documented in `packages/fabcore/README.md`.
  - `packages/workflows/lure/` (`luregen`; the `fab` CLI and the toolpath/slicing engine live here until M2 #156 moves them into a `fabkit` package, and `fab make` reads `LureConfig` until the job manifest M1 #155): `config/` (`LureConfig`, lure path keys), `profile/`, `families/` (one module per bait family behind a Protocol), `geometry/`, `physics/`, `dfm/`, `fab/printer/`, `fab/router/cam/` (lure CAM ops and job), `report/`, `commands/`, `cli.py`, `api/` (web). Heavy deps (build123d/OCP, OpenCV, shapely, trimesh, Orca) live here.
  - The old `luregen.*` paths of moved modules (`luregen.fab.router.post`, `luregen.viewer.binfmt`, `luregen.progress`, …) are `sys.modules` aliases of the fabcore modules. New code imports `fabcore` directly.
  - `uv sync` installs everything (default groups `dev` + `lure`); `uv sync --no-group lure` or `uv sync --package fabcore` installs fabcore's deps only.
- **CLI subcommands self-register:** each is a module in `packages/workflows/lure/src/luregen/commands/` exposing `register(app)`. A module with `GROUP = "lure"` lands under `fab lure`, otherwise at the top of `fab`. Add a module and never edit `cli.py`. Another workflow package adds its group through the `fabkit.workflows` entry point (`name = "pkg.mod:register"`). Import heavy libraries inside the command function.
- **Environment variables** are `FABKIT_*`, read through `fabcore.env.get("NAME")`, which falls back to the old `LUREGEN_*` name for one release. The printer G-code marker `; LUREGEN_PAUSE` is output format, not an env var, and stays.
- **Contracts:**
  - Router IR `fabcore.fab.router.ir` (`Program` → `Setup`, `Tool`s, `Operation`s of moves): what CAM produces and every post consumes.
  - `luregen.profile.table.StationTable`: nose and tail tips plus interior stations `x, center_z, v_radius, half_width`, with a CSV v1 format. Produced by F1, consumed by F2.
  - `luregen.config.LureConfig`: a resolved config is self-contained (`resolved.toml` reloads without the catalogs).
- **Coordinates:** x from the nose tip (0) toward the tail, z up (0 = horizontal axis through the nose tip), y lateral with the body symmetric about y = 0. Lengths in mm, mass in g (reports also show oz), densities in g/cm³.
- **Outputs** go to `builds/<family>/<variant>/<YYYYMMDD-HHMMSS>-<gitsha>[-dirty]/` (gitignored), with a `latest` symlink (without `.git`, e.g. in the image, the stamp comes from `FABKIT_GIT_SHA` / `FABKIT_GIT_DIRTY`). `fab make` reads only a build folder.

## Web app (#54)

- **The backend owns all logic.** The browser only edits and displays. It receives JSON or binary arrays, never TOML or raw G-code to parse: there is one G-code parser (Python) and it feeds both viewers.
- **Every UI action maps to a CLI command**, so it's reproducible from the terminal. Jobs run `python -m luregen --progress json <cmd> …` (= `fab …`) as subprocesses.
- **Progress protocol:** with `--progress json` (env `FABKIT_PROGRESS=1`), commands print `@@progress {"stage", "frac", "msg"}` and `@@result {…}` lines to stderr through `fabcore.progress.emit(...)` / `result(...)`. Both are no-ops otherwise, so call them unconditionally.
- **API:** `luregen.api.app.create_app(root)` is the FastAPI factory. Add routes as an `APIRouter` included under `/api` before the static mount (the SPA at `/` is mounted last). Import FastAPI only under `luregen/api/`; the CLI must work without the `web` group.
- **Types:** after changing the API, run `uv run fab serve --dump-openapi web/openapi.json` and `npm run gen:api` and commit both (CI diff-checks them).
- **Frontend:** Vite + Svelte 5 + TypeScript (no SvelteKit), Pico CSS, our own grouped parameter editor driven by the form schema's `x-*` hints (tabs, basic/advanced, tables; see `luregen.api.formschema` R10–R12; @sjsf/form stays installed but is no longer used). Cards share one grid (nested objects and tables are cards of their own), and labels show the field's pydantic `description` as a hover/focus tooltip, so every config field needs a one-line description (a test enforces it), three-cad-viewer for the model, our own three.js renderers for G-code. `three` has exactly one version, equal to three-cad-viewer's, and is deduped (`resolve.dedupe` and an npm `overrides` entry).
- **npm dependencies are pinned exactly, like Python ones,** and only in W0-style infra PRs: feature branches never touch `web/package.json` or `web/package-lock.json`.
- Viewer design takes ideas from OrcaSlicer, Fluidd, Mainsail, OctoPrint and gSender. **Reimplement; never copy code.**
- **Layout:** `web/` has `src/` (App, `lib/` with `client.ts` and the generated `api.d.ts`), `openapi.json`, `vite.config.ts`. `web/dist/` is the build output that `fab serve` serves; `uploads/` holds user uploads (both gitignored).

## Commands

```
uv run fab --help                         # shop commands + workflows; `fab lure --help`
uv run fab lure build spec/designs/glide/variants/<v>.toml [--set key=value]
uv run fab make builds/glide/<v>/latest --format print|cnc [--machine <name>]
uv run fab verify a.nc [b.nc …] [--stock-top 0.125in] [--out DIR]   # G-code gate, any source
uv run pytest
uv run ruff check && uv run ruff format

uv sync --group web                       # FastAPI/uvicorn for the web app
uv run fab serve [--host 127.0.0.1 --port 8000 --root .] [--dump-openapi web/openapi.json]
cd web && npm ci && npm run dev           # Vite on :5173, proxies /api to :8000
npm run build | check | lint | format | gen:api
```
Python 3.13 via uv.

**Dev host: Windows 11** (#148), checkout at `C:\Users\Josh\dev\fabkit`, next to VectorCraft, Fusion 360 and Carbide Create. WSL is no longer used. CI on Linux stays the reference, and a `windows-latest` job runs the same tests.
- Node and npm are the system install (`C:\Program Files\nodejs`, already on `PATH`); CI pins Node 24.
- `uv run pytest` passes without `PYTHONUTF8`: every text read/write names `encoding="utf-8"` (ruff `PLW1514` catches the calls it can type) and `write_text` uses `newline="\n"`, so outputs are byte-identical across OSes. `.gitattributes` keeps text LF whatever `core.autocrlf` says.
- Build-dir `latest` is a symlink where allowed, else a directory junction (Windows without Developer Mode), else a pointer file. Read it through `fabcore.report.build_dir` (`resolve_build_dir`, `latest_target`, `follow_latest`), never `is_symlink()`.
- Slicing on Windows runs the pinned portable zip (`windows_zip_url` in `machine.toml`), unzipped into `%USERPROFILE%\.cache\luregen\slicers`; no `xvfb-run`, no Docker runtime.
- Linux hosts (CI, the image) need `libgl1 libx11-6` for the OCP wheel; slicing there uses `xvfb-run` only for thumbnails.

## Issue hierarchy

- Labels: `type:epic` (#154 fabkit, #1 lure), `type:feature`, `type:task`; `area:{infra,profile,geometry,physics,dfm,print,cnc,field}`; `needs-input` (waiting on the owner: images, sample G-code, measured weights); `blocked`.
- Features are sub-issues of their epic; tasks are sub-issues of a feature. The installed `gh` (2.23) has no sub-issue flags, so link with the REST API (the child's numeric `id`, not its number):
  ```
  C=$(gh api repos/lopezj1/fabkit/issues/<child> --jq .id)
  gh api repos/lopezj1/fabkit/issues/<parent>/sub_issues -F sub_issue_id="$C"
  ```
- **The issue body is the current truth. Comments are history.** When a decision changes scope or design, edit the body (and the epic's decisions list if it's cross-cutting), then mention the change in a comment.
- `gh` 2.23's `gh pr edit` fails (it queries the deprecated classic Projects API). Edit PR bodies with `gh api -X PATCH repos/{owner}/{repo}/pulls/<n> --input -` and a `{"body": …}` JSON payload. `gh pr create`, `gh issue …` and `gh api` work.

## Branch / worktree / PR workflow

- Never commit to `main`. One branch + worktree per **feature**, inside the project (gitignored, excluded from ruff) so it stays within Claude Code's working directory:
  ```
  git fetch origin
  git worktree add .claude/worktrees/<feature#>-<slug> -b feat/<feature#>-<slug> origin/main
  cd .claude/worktrees/<feature#>-<slug> && uv sync
  ```
  Create worktrees by hand with this naming, not with the agent tool's auto-named worktree isolation; branch names tie work to issues.
- Commits reference the task: `profile: fit EFD contour (#14)`.
- When the feature is done, open one PR (template in `.github/`). It has `Closes #<feature>` and a `Closes #<task>` line per completed task, and gets squash-merged by the owner on GitHub.
- **Cleanup after merge:** GitHub deletes the remote branch automatically (`delete_branch_on_merge` is on). Local worktrees and branches are removed by `tools/cleanup_worktrees.sh`, which runs at the start of every session (see Session protocol). It removes a worktree only when its PR is merged, the merged head equals the local branch tip, and there are no uncommitted changes; everything else is kept and reported. Use `--dry-run` to preview.

## Parallel work (subagents + worktrees)

- Features with no dependency between them run in parallel, one background agent per feature or feature part, each in its own worktree. The dependency order is in each epic's body (#154, #1).
- The orchestrating session creates the worktrees (naming above) and gives each agent its absolute worktree path. Agents work only inside that path.
- **Don't touch shared files on a feature branch:**
  - `pyproject.toml` (root and `packages/*/pyproject.toml`)/`uv.lock`, `web/package.json`/`web/package-lock.json`: all dependencies are pinned in F0 and W0. If one is truly missing, stop and report back instead of adding it.
  - `cli.py`: add a `commands/` module instead.
  - Another feature's modules.
  - The contracts above: change those only in their own feature's PR, and announce it on the epic.
- **A feature may land in several PRs** (e.g. F6a then F6b). Each PR closes only its own tasks, and the last one also closes the feature.
- Before opening a PR, rebase on `origin/main` and rerun ruff and pytest. The owner merges PRs; agents never merge.

## Session protocol

1. **Start:**
   - From the main checkout, run `git pull --ff-only` on `main` and then `tools/cleanup_worktrees.sh` to clear merged feature worktrees. Mention anything it kept that looks stale.
   - Identify the active feature/task (ask if unclear), then `gh issue view <n> --comments` for it and its parent feature.
2. **During:** keep work inside that feature's worktree. If something affects another feature, comment on that issue.
3. **End:** post a session log comment on each issue worked on:
   ```
   ### Session log — YYYY-MM-DD
   **Done:** …
   **Discoveries:** …
   **Decisions:** … (issue body updated: yes/no)
   **Next:** …
   **Links:** commits / PR / build report
   ```
   Tick completed checklist items in the issue body.

## Sessions and dev logs

- One Claude Code session per feature, started in this repo folder, ending in a PR. No long-running sessions, and no work for other repositories from here.
- At the end of each feature, add a dev-log entry `docs/devlog/YYYY-MM-DD-<slug>.md`: what changed, before/after numbers, gotchas, screenshots. Diagram sources and renders go in `docs/devlog/assets/`. No licensed character art in this public repo.
- Blog posts are written in separate sessions in `C:\Users\Josh\Documents\quartz-blog`, from dev logs and PRs only.

## Public repo hygiene

- Keep commercial plans, product naming and licensing discussion out of the repo, issues and commits. Those stay in the private spec doc (link in `CLAUDE.local.md`).
- Third-party CAM/post sources are design references only: reimplement, never copy code.
- Sanitize sample G-code before committing it: strip local file paths and usernames from header comments.

## Known pitfalls (details live in the feature issues)

- build123d `offset_3d` / Shell **segfaults** on the pointed-nose loft. Build cavities as an explicit inset loft. Run risky OCCT ops in a subprocess.
- After every boolean, assert `is_valid` and the expected solid/shell count. A sealed print section is 1 solid with 2 shells.
- 2.5D roundover fails on a single periodic closed spline. Build the outline as dorsal and ventral splines joined at nose and tail vertices, and clamp the radius with `max_fillet()`.
- Lofts: every section needs the same edge count and start point. Close the tips with a `Vertex`, not near-zero sections.
- Loft section splines also need identical parameters (`make_spline(periodic=True, parameters=linspace(0, 1, n+1))`). With chord-length parameters, egg and teardrop lofts with tip vertices fail.
- build123d `tessellate`, `export_stl` and `Mesher` use relative deflection and a cached triangulation, and BRepMesh ignores deflection on the pointed loft face. Mesh through `luregen.geometry.export.tessellate`.
- Don't use `Solid.max_fillet()`; use `envelope.max_fillet` (a bounded bisection). Don't constrain tip tangents on the profile25d outline.
- The OrcaSlicer AppImages need glibc 2.38 (Ubuntu 24.04); hosts with older glibc (Debian 12 has 2.36) run them in a container (`tools/orca-runtime/Dockerfile`). That needs `docker run --init`: with `xvfb-run` as PID 1 it never gets Xvfb's ready signal and hangs. Choose the runtime with `machine.toml [runtime] mode = auto|host|docker` or `FABKIT_SLICER_RUNTIME`.
- The Windows OrcaSlicer 2.5.1 CLI segfaults (exit 0xC0000005, no output) when a filament is loaded with a machine profile that sets `printer_extruder_id`. `[apps.orca] windows_drop_keys` removes it from temporary profile copies at slice time on Windows only. The Windows CLI prints nothing to stdout except for `--info`; read `result.json` and the exit code.
- OrcaSlicer: never mix the Snapmaker Orca fork's profiles with upstream's binary, or vice versa. The U1 stock process enables the prime tower (pass `--enable-prime-tower=0`). Feed STL, not 3MF. Boolean overrides use `--key=0`.
- Carbide Motion rejects G80–G83 (expand drilling into pecks) and ignores G54–59 (never emit G10/G92). `M6 Tn` triggers its tool-change prompt and the BitSetter. Post in mm. Snap arc endpoints to the output precision (avoids GRBL error 33).
