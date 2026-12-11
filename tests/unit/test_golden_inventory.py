"""Every file in tests/golden/ is regenerated and compared byte for byte by a test (#139).

`test_post.test_golden` covers the post goldens (`router_jobs.JOBS`), and
`test_cnc_3d.test_setup2_golden_and_verified` the 3D setup folders. A golden file that no
test regenerates would silently stop guarding the output, so the inventory is pinned here.
"""

from router_jobs import GOLDEN, JOBS

CNC3D = {
    "cnc3d_single/setup2.nc",
    "cnc3d_split/setup2_01_flat_3.175.nc",
    "cnc3d_split/setup2_02_ball_3.175.nc",
}


def test_every_golden_file_is_covered():
    on_disk = {p.relative_to(GOLDEN).as_posix() for p in GOLDEN.rglob("*") if p.is_file()}
    covered = {f"{name}.nc" for name in JOBS} | CNC3D
    assert on_disk == covered


def test_goldens_are_plain_lf_ascii():
    for path in GOLDEN.rglob("*.nc"):
        data = path.read_bytes()
        assert b"\r" not in data, path
        data.decode("ascii")
        assert data.endswith(b"\n"), path
