# fabkit

A shop monorepo for turning art, photos and specs into machine-ready output for a 3D printer (Snapmaker U1 via OrcaSlicer) and a CNC router (Shapeoko 3 XXL / Carbide Motion). It holds four things:

- **A knowledge base** (`kb/`): machines, materials, processes and sources, with every number backed by one value in `spec/`.
- **A shared fabrication core** (`packages/fabcore`): config layering, units, G-code parsing, the router IR, post-processor, verify/simulation and build stamps, used by every workflow.
- **Workflows**: each one goes from an input (an image, a profile photo, vector art) to a build and on to G-code. The CLI is `fab`; each workflow is a sub-command group, and `fab make` turns any build into G-code.
- **Claude Code skills**: the repo is a plugin marketplace. Its `fabkit-shop` plugin answers shop questions from the kb, reviews any `.nc` before it runs and CAMs aluminum in Fusion; `lure-design` is a project skill of the checkout. Install and usage: [`docs/skills.md`](docs/skills.md). The general VectorCraft skills (engraved acrylic, layered signs) are their own plugin: [`lopezj1/art-to-cnc`](https://github.com/lopezj1/art-to-cnc).

| Workflow | CLI | Status |
|---|---|---|
| Fishing lures (3D) | `fab lure build\|check\|profile` | Working: the first workflow, described below |
| Edge-lit acrylic (2.5D) | `fab edge-lit …` | Planned (#141, #143, #144) |
| Layered wood sign | | Later (#145) |

```
fab --help                 # shop commands (make, serve, toolpath, analyze-gcode, sync-profiles) and workflows
fab lure --help            # the lure workflow's commands
```

The project was called **lure-generator** until #137: the old `lure` command still works for one release (`lure build` → `fab lure build`, `lure fab` → `fab make`) and prints a deprecation note, and `LUREGEN_*` environment variables are read as aliases of the `FABKIT_*` ones.

The plan and progress live in the GitHub issues: epic #136 (fabkit), #1 (lure pipeline) and #54 (web app). Hobby project.

## Lure workflow

Code-first, config-driven pipeline for designing and manufacturing fishing lures:

**profile image + TOML spec → balanced CAD model (STEP/STL) → G-code**.

The first lure family is a two-section jointed **glide bait** that hangs level and is tuned to float, suspend or slow-sink in salt water once hardware is added. A local web app sits on top of the same pipeline for editing configs, previewing the model and toolpaths, and running jobs.

### What it does

| Step | Command | Output |
|---|---|---|
| Profile | `fab lure profile <photo>` | Station table (CSV) from a side-profile photo, with a debug overlay. A sheet of paper, an ArUco marker or a known length for scale. |
| Build | `fab lure build <variant.toml>` | Head and tail sections with joint, cavity, ballast and trim pockets and screw-eye bosses. A balance solver tunes walls, keel and ballast to the sink target and level hang across the hardware weight range. DFM rules check the result. STEP/STL, `report.json`/`report.md`, `resolved.toml`. |
| Check | `fab lure check <build>` | Re-runs the DFM rules on an existing build. |
| Print | `fab make <build> --format print [--parts fin]` | Upright sections sliced with OrcaSlicer for the U1: tree supports with a PLA/PETG interface under the belly, thumbnails, optional pause. A separate TPU tail fin is sliced on its own, flat, on the TPU tool (also for CNC builds, which print only the fin). |
| CNC | `fab make <build> --format cnc` | Two glued halves: glue-face pockets (ballast, air, the fin slot), wire groove and flip pins (setup 1), then 3D roughing, 1/32" finishing and cut-out with tabs (setup 2). One `.nc` per tool by default (BitSetter tool changes), a setup sheet and a cut simulation. |
| Web app | `fab serve` | Parameter editor in tabs, 3D model with section planes, print and CNC generation with toolpath previews, build history and compare, downloads, live jobs. |

Default variant (`glide_2oz_tpu_fin`): PETG head and tail with a separate flexible TPU tail fin held in a slot by an M2 screw, sized from a 2 oz target: 159 mm, 56.1 g (1.98 oz), slow sink at 1.04 g/cm³, CG within 0.5 mm of CB fore/aft, about 2 h 20 min to print all three parts. `striper_175_petg` (175 mm PETG, no fin): 74 g (2.6 oz), about 2 h 45 min.

## Layout

```
spec/      data only: designs/<family>/ (family.toml, profiles/, variants/), machines/<machine>/
           (printers and routers), hardware/, materials.toml
kb/        knowledge base (Markdown): machines, materials, processes (aluminum), sources, logs
packages/  uv workspace members:
  fabcore/          shared fabrication core (config layering, units, G-code, router IR, post,
                    verify/sim, viewer format, build stamps); light deps only
  workflows/lure/   the `luregen` package and the `fab` CLI: profile, geometry, families, physics,
                    dfm, fab/{printer,router/cam}, report, api (web backend), commands
web/       Vite + Svelte 5 + TypeScript front end
docker/    single-image deploy (API + SPA + OrcaSlicer) and compose file
plugins/   Claude Code plugin fabkit-shop (its kb/ and spec/ are symlinks to the root
           folders); the marketplace is .claude-plugin/marketplace.json
docs/      deploy guide, viewer binary format, skills
tools/     dev scripts (slicer runtime image, worktree cleanup, issue seeding)
tests/
builds/    generated outputs (gitignored): builds/<family>/<variant>/<stamp>/ with a `latest` link
```

Anything tuned between builds (dimensions, densities, targets, machines, tools, feeds) is TOML/CSV in `spec/`. Configs layer as `spec/designs/_common.toml` ← `family.toml` ← variant ← `--set key=value`, and every build writes its fully resolved config.

## Setup

```
sudo apt-get install -y libgl1 libx11-6 xvfb   # OCP wheel needs libGL/libX11; xvfb for slicer thumbnails
uv sync                                        # Python 3.13
uv run fab --help
```

Slicing needs OrcaSlicer 2.5.1. Its AppImage requires glibc 2.38 (Ubuntu 24.04+); on older hosts it runs in a container built from `tools/orca-runtime/` (selected automatically, see `spec/machines/snapmaker_u1/machine.toml`).

## Usage

```
uv run fab lure build spec/designs/glide/variants/glide_2oz_tpu_fin.toml [--set buoyancy.target_sink=suspend]
uv run fab lure check builds/glide/glide_2oz_tpu_fin/latest
uv run fab make builds/glide/glide_2oz_tpu_fin/latest --format print        # head, tail, fin
uv run fab lure build spec/designs/glide/variants/glide_2oz_tpu_fin.toml \
  --set process.method=cnc --set process.material=basswood
uv run fab make builds/glide/glide_2oz_tpu_fin/latest --format cnc          # wood head + tail
uv run fab make builds/glide/glide_2oz_tpu_fin/latest --format print        # the TPU fin only
uv run fab lure build spec/designs/glide/variants/striper_175_petg.toml --set process.method=cnc \
  --set process.material=basswood --set process.rigging=through_wire        # no fin
```

A build takes a couple of minutes because the balance solver rebuilds the internals a few times; rebuilding from a `resolved.toml` reuses the solved values.

### Profile photos

`fab lure profile` traces a dark silhouette on a light background. The easiest scale reference is a plain sheet of printer paper (US Letter by default):

```
uv run fab lure profile side.jpg -o profile.csv --scale paper [--paper letter|a4|<W>x<H>] [--nose right]
```

- Lay the lure on its side (or a traced or printed profile) on the sheet, at least a few mm from every edge, and put the sheet on a **darker, plain surface**. Keep the whole sheet in frame with some of the surface visible around it.
- Line the lure up with the photo's horizontal: the body axis is the image's x axis after rectification (the sheet's in-photo rotation is kept).
- Shoot from **directly above**, as far away as framing allows (≥ 1 m with the phone's 2–3× lens if it has one). The sheet's corners correct tilt in the paper plane, but anything above the paper is magnified by about its height over the camera distance: the outline of a lure lying on its side sits at about half its thickness, so a 25 mm thick lure shot from 60 cm reads ~2 % long, and from 1.2 m ~1 %. A traced or printed profile has no such error.
- Even, diffuse light; avoid hard shadows across the sheet's edges and glare on the paper.

The debug overlay draws the detected sheet and reports mm/px and the **aspect error**: the sheet's aspect ratio estimated from its corners against the nominal one. Above ±2 % a note is printed (the sheet is curled or the wrong size, the lens distorts, or the shot is very oblique); above ±15 % the quadrilateral is rejected. When one side of the sheet is parallel to the image plane the ratio can't be estimated and it reads "not observable", which is harmless.

Other scales: `--scale aruco` (a printed DICT_4X4_50 marker in the lure's plane, `--marker-mm`), `--scale length --length <mm>` (no tilt correction), or `auto` (marker, then sheet, then length). In a config the same choice is `profile.scale` and `[profile.paper] size = "letter" | "a4" | "custom"` (`width_mm`, `height_mm`, `inset_mm`).

## Web app

Development (two terminals; Node 24):

```
uv sync --group web && uv run fab serve       # API on :8000
cd web && npm ci && npm run dev                # Vite on :5173, proxies /api
```

Deployment is one Docker image with compose; see [docs/deploy.md](docs/deploy.md). The app has no authentication, so keep it on the LAN.

The app has five pages: **Design**, **Model**, **Print**, **CNC** and **Builds & jobs**. The header picks the design and variant and shows the current build. The layout works from a phone to a large monitor, and each preview has a fullscreen button.

**Design:** the variant's parameters in tabs (Shape & size, Weight & balance, Hardware, Print, CNC, Advanced). Each tab shows the few values you tune per lure; expert settings sit in collapsed "More …" sections. Lists like hardware, air pockets, sink bands and CAM operations are editable tables. Errors show inline as you type; Save writes the variant TOML (comments kept) and Build runs `fab lure build`.

![Design page: Shape & size tab with size, profile, joint and material cards, and the Save / Build bar](docs/images/design.png)

**Model:** the built lure with a live section plane, and the balance report.

![Model page: 3D model with an X section through the joint, section stats and balance report](docs/images/model.png)

**Print:** generate print G-code for the current build (`fab make --format print`), download it, and preview it by feature with layer and move scrubbing, the prime tower and the pause plane.

![Print page: fab bar with downloads above the head section sliced upright with belly supports, colored by feature](docs/images/print.png)

**CNC:** generate the CNC job (`fab make --format cnc`), download the per-tool files, and preview them as one job, colored by tool, with stock, bounds, work zero and a time scrubber.

![CNC page: fab bar with downloads above four halves on one blank with roughing and finishing toolpaths](docs/images/cnc.png)

**Builds & jobs:** build history with balance numbers and verdicts, compare, downloads (STEP, STL, 3MF, GLB, G-code, NC, zip), and the jobs with live logs.

![Builds and jobs page: two builds with their mass, density, CG/CB offsets and verdicts, the download list and the job list](docs/images/builds.png)

## Status

The v1 pipeline and web app are complete. Still open:

- CNC builds aren't balanced yet: the solver only tunes print builds (#107).
- Measured hardware weights (#23) and machine/tool details (#28) replace the current placeholders.
- A real profile photo (#9); builds use a preset station table until then.
- Field calibration from tank tests (#29), multi-color zones (#52), a smaller deploy image (#82).
