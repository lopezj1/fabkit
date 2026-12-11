# Sources

The citation keys used across `kb/` and in the provenance comments in `spec/`. Each entry is a link plus a summary in our own words of what we took from it. Transcripts, page copies and vendor drawings are **not** in this public repo: they stay in `shapeoko_params/sources/` on the dev host (see the last section).

| Key | Source | What we used it for |
|---|---|---|
| **[C3D-V]** | Carbide 3D, "Aluminum speeds and feeds" video, 2019: <https://www.youtube.com/watch?v=RH4AXz_rtPo> | Starting recipes for Carbide 3D's 1/8in 2-flute and 1/4in 3-flute end mills (pocket, contour, adaptive) at 10k–16k rpm; the "router can't go below ~16k rpm, so move proportionally faster" rule; a tool pulling out of the collet (tighten with both wrenches); a light film of oil on the flutes; always leave finishing passes. Normalised in `processes/aluminum/recipe.md` §2. |
| **[NYC]** | NYC CNC, "Shapeoko Feeds & Speeds and Machining Tips!", 2020-12-30: <https://www.youtube.com/watch?v=b8CndwnfoCM> | Minimum chip about 0.001in; single-flute tools cut aluminum dry with air; cheap single-flute tools are unbalanced above ~20k rpm; the three-slot test part; a shallow, wide adaptive (0.003in/tooth, DOC 0.030, WOC 0.23) beat a deep, narrow one without chatter; ~18 lbf practical force and ~280 W measured on a Shapeoko-class machine; prep checklist (belts, V-wheels, tram, calibration cut, simulate). |
| **[RC]** | Richard Cournoyer, Shapeoko aluminum video, 2016: <https://www.youtube.com/watch?v=PWMIHLF6D6Y> | Machine checks before aluminum (fasteners, V-wheels, Z belt); coated cutters; no long drills in the router; WD-40 drip; a final facing pass in four directions to average out deflection; a sock over the router intake against chips. His 4-flute chip loads are below the rubbing floor for a 1-flute tool and were not used. The video description points to extra DWP611 collet sizes (open gap, see `processes/aluminum/README.md`). |
| **[GB-M]** | Shapeoko CNC A-to-Z (community GitBook), "Cutting metal": <https://shapeokoenthusiasts.gitbook.io/shapeoko-cnc-a-to-z/cutting-metal> | Minimum chip by tool size (0.001in for ≥1/4in, 0.0005in for ≤1/8in); unit power K = 3.34 in³/min/hp for 6061; ~20 lbf practical force; adaptive and slotting starting points for a 1/8in tool; air blast; dial 1 as the aluminum speed. |
| **[GB-F]** | Same GitBook, "Feeds and speeds basics": <https://shapeokoenthusiasts.gitbook.io/shapeoko-cnc-a-to-z/feeds-and-speeds-basics> | Radial chip thinning, h_eff = f_z × 2√(r(1−r)) for r = WOC/D < 0.5. Also the source of the wood/plastic tables in `spec/machines/shapeoko3_xxl/feeds.toml` (via the calculator below). |
| **[C3D-T]** | Carbide 3D shop pages for the #278Z (<https://shop.carbide3d.com/products/278z-25-single-flute-zrn>) and #274Z (<https://shop.carbide3d.com/products/274z-125-single-flute-zrn>) | Geometry only: 278Z D 0.250, LOC 0.75, OAL 2.5, shank 0.250; 274Z D 0.125, LOC 0.50, OAL 1.5, **shank 0.125**. Both single flute, ZrN coated. |
| **[DS]** | DanStory's linear-rail build thread, Carbide 3D community: <https://community.carbide3d.com/t/19515> | The Project 1 plate designs; cast tooling plate (ATP-5) for the remade adapter plate; the designer faced plates on a manual mill. |
| **[S3SBB]** | Carbide 3D drawing of the Shapeoko 3 standard wasteboard / bed bolt pattern (PDF; source URL not recorded) | Bed bolt positions used to verify the fixture-plate slots in `processes/aluminum/parts_plan.md` §6. |
| **[STEP]**, **[STEP2]** | Carbide 3D STEP models of the plates and the fixture plate (dev host `shapeoko_params/step/`) | Measured with `processes/aluminum/analysis/step_features.py`; reports in `processes/aluminum/analysis/reports/`. |
| **[NC]** | Our own measurements of the posted coupon G-code | `processes/aluminum/analysis/reports/nc_report*.json`. |
| **[CALC]** | The owner's feeds and speeds calculator: <https://github.com/lopezj1/cnc-feeds-speeds-calculator> (`calculator.js` at cb0ad50) | Wood and plastic chipload, DOC, stepover and plunge tables, ported into `feeds.toml`; formulas in [`../processes/feeds_and_speeds.md`](../processes/feeds_and_speeds.md). |
| **[J]** | Engineering judgement | A hypothesis, not a source. The dial-in coupon and `logs/dialin_log.csv` replace it with measurements. |

Not fetched or not usable:
- Thingiverse thing 4183138 (<https://www.thingiverse.com/thing:4183138>): the page and API returned HTTP 403. One build photo from it is cited as [PHOTO] in the parts plan.
- Carbide 3D's single-flute (278Z) aluminum video mentioned in [DS] was not found.
- Sandvik Coromant's circular-interpolation feed formula (used in recipe §6) was not fetched; treat as [J].
- Autodesk's page on using Claude with Fusion: <https://www.autodesk.com/campaigns/fusion-360/claude-fusion>.

## Notes in this folder

- [`video_coverage.md`](video_coverage.md): every tip from the three videos, where it went (recipe, coupon test, nowhere) and the gaps still open. Our own notes; timestamps point into the videos.

## Kept out of git (dev host only)

`~/shapeoko_params/sources/` holds the working copies these summaries came from: video transcripts and descriptions (`videos/`), saved web pages and JSON (`web/`: GitBook pages, the build thread, Carbide 3D shop JSON, Thingiverse errors), and the wasteboard PDF. They are third-party copyrighted material and must not be committed here. Re-fetch from the links above when needed.
