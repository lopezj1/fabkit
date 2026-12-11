"""Custom CAM for the router (F7b): 2.5D shapely ops, setup planner, job output.

- `ops2d`: face, pocket (offset rings), profile with tabs, peck drill / helical bore, groove.
  Each op returns IR moves (`fabcore.fab.router.ir`) in work coordinates.
- `setups`: stock layout of the CNC halves, part → setup transforms, the flip about X, and
  the two-setup plan (glue face, then outer face).
- `heightmap`: alias of `fabcore.fab.router.heightmap` (z-buffer heightmaps, flat/ball
  drop-cutter dilations), moved there with the simulation (#139).
- `ops3d`: z-level roughing and parallel raster finishing on those heightmaps (#42).
- `job`: `fab make --format cnc` from a build folder: plan, post, split by tool, verify,
  simulate against the halves and write the setup sheet (#43).
"""
