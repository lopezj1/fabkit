import dataclasses
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

import pytest

from luregen.fab.printer import orca
from luregen.fab.printer.machine import load_machine
from luregen.fab.printer.orca import (
    SlicerError,
    build_command,
    choose_runtime,
    docker_prefix,
    find_slicer,
    format_override,
    slice_stl,
)

REPO = Path(__file__).resolve().parents[2]
U1 = REPO / "spec" / "machines" / "snapmaker_u1"

# Stands in for orca-slicer: writes plate_1.gcode and result.json into --outputdir, and
# records the machine profile it was given (to check the Windows key drop).
FAKE_SLICER = """
import json, sys
from pathlib import Path
args = sys.argv[1:]
out = Path(args[args.index("--outputdir") + 1])
print("args: " + " ".join(args))
machine = args[args.index("--load-settings") + 1].split(";")[0]
seen = Path(machine).read_text(encoding="utf-8")
(out.parent / "machine-seen.json").write_text(seen, encoding="utf-8")
(out / "plate_1.gcode").write_text(";LAYER_CHANGE\\n;Z:0.2\\nG1 X1 E1\\n", encoding="utf-8")
(out / "result.json").write_text('{"return_code": 0, "error_string": "Success."}', encoding="utf-8")
"""


def make_fake_slicer(folder: Path) -> Path:
    """An executable that runs FAKE_SLICER: a shell script on POSIX, a .cmd on Windows."""
    script = folder / "fake_orca.py"
    script.write_text(FAKE_SLICER, encoding="utf-8")
    if sys.platform == "win32":
        launcher = folder / "fake-orca.cmd"
        launcher.write_text(f'@"{sys.executable}" "{script}" %*\r\n', encoding="utf-8")
        return launcher
    launcher = folder / "fake-orca"
    launcher.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', encoding="utf-8")
    launcher.chmod(0o755)
    return launcher


@pytest.fixture
def u1(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("LUREGEN_SLICER", raising=False)
    monkeypatch.delenv("LUREGEN_SLICER_RUNTIME", raising=False)
    return dataclasses.replace(load_machine(U1), cache_dir=tmp_path / "cache")


def test_format_override():
    assert format_override("enable-prime-tower", False) == "--enable-prime-tower=0"
    assert format_override("wall-loops", 4) == "--wall-loops=4"
    assert format_override("ironing-type", "no ironing") == "--ironing-type=no ironing"


def test_build_command(u1):
    profiles = u1.profile_paths()
    cmd = build_command(Path("/opt/orca"), profiles, u1.overrides, Path("/w/head.stl"), Path("/o"))
    assert cmd[:3] == ["xvfb-run", "-a", str(Path("/opt/orca"))]
    assert cmd[3:5] == ["--slice", "0"]
    assert cmd[cmd.index("--load-settings") + 1] == f"{profiles['machine']};{profiles['process']}"
    assert cmd[cmd.index("--load-filaments") + 1] == str(profiles["filament"])
    assert "--enable-prime-tower=0" in cmd
    assert "--sparse-infill-density=100%" in cmd
    assert "--seam-position=back" in cmd
    assert cmd[-3:] == ["--outputdir", str(Path("/o")), str(Path("/w/head.stl"))]
    bare = build_command(Path("/opt/orca"), profiles, {}, Path("/w/a.stl"), Path("/o"), xvfb=False)
    assert bare[0] == str(Path("/opt/orca"))


def test_missing_binary_gives_clear_error(u1, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setattr(orca, "is_windows", lambda: False)
    with pytest.raises(SlicerError, match=r"OrcaSlicer 2\.5\.1 not found.*AppImage"):
        find_slicer(u1, u1.slicer(), fetch=False)
    monkeypatch.setenv("LUREGEN_SLICER", "/nonexistent/orca")
    with pytest.raises(SlicerError, match="LUREGEN_SLICER"):
        find_slicer(u1, u1.slicer(), fetch=False)


def test_cached_apprun_is_found(u1, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setattr(orca, "is_windows", lambda: False)
    apprun = u1.cache_dir / "orca-2.5.1" / "squashfs-root" / "AppRun"
    apprun.parent.mkdir(parents=True)
    apprun.write_text("#!/bin/sh\n", encoding="utf-8", newline="\n")
    assert find_slicer(u1, u1.slicer(), fetch=False) == apprun


def test_windows_portable_zip_is_unzipped_and_found(u1, monkeypatch):
    """On Windows the pinned portable zip is fetched once, unzipped, and its exe used."""
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setattr(orca, "is_windows", lambda: True)
    for key, nested in (("orca", ""), ("snapmaker", "Snapmaker_Orca_Windows_V2.4.1_portable/")):
        app = u1.slicer(key)
        assert app.windows_zip_url.endswith("_portable.zip") and app.windows_exe.endswith(".exe")
        with pytest.raises(SlicerError, match="portable zip"):
            find_slicer(u1, app, fetch=False)
        fetched = []

        def fake_download(url, dest, timeout=60.0, nested=nested, app=app, fetched=fetched):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as zf:
                zf.writestr(nested + app.windows_exe, b"MZ")
                zf.writestr(nested + "resources/x.txt", b"x")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(buf.getvalue())
            fetched.append(url)
            return dest

        monkeypatch.setattr(orca, "download", fake_download)
        exe = find_slicer(u1, app)
        assert exe.name == app.windows_exe and exe.read_bytes() == b"MZ"
        assert fetched == [app.windows_zip_url]
        assert find_slicer(u1, app, fetch=False) == exe  # cached, no second download
        assert not list(orca.app_cache_dir(u1, app).glob("*.zip"))


def test_windows_runtime_is_host_and_refuses_docker(u1, monkeypatch):
    monkeypatch.setattr(orca, "is_windows", lambda: True)
    monkeypatch.setattr(orca, "host_glibc", lambda: None)
    app = u1.slicer()
    assert choose_runtime(u1, app, Path("C:/x/orca-slicer.exe")) == "host"
    monkeypatch.setenv("LUREGEN_SLICER_RUNTIME", "docker")
    with pytest.raises(SlicerError, match="not supported on Windows"):
        choose_runtime(u1, app)


def test_without_keys(tmp_path: Path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps({"x": 1, "printer_extruder_id": ["1"]}), encoding="utf-8")
    b.write_text(json.dumps({"x": 2}), encoding="utf-8")
    out = orca.without_keys([a, b], ("printer_extruder_id",), tmp_path / "trim")
    assert out[1] == b and out[0] == tmp_path / "trim" / "a.json"
    assert json.loads(out[0].read_text(encoding="utf-8")) == {"x": 1}


def test_choose_runtime(u1, monkeypatch):
    monkeypatch.setattr(orca, "is_windows", lambda: False)
    app = u1.slicer()
    monkeypatch.setattr(orca, "host_glibc", lambda: "2.39")
    assert choose_runtime(u1, app) == "host"
    monkeypatch.setattr(orca, "host_glibc", lambda: "2.36")
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/docker")
    assert choose_runtime(u1, app) == "docker"
    monkeypatch.setattr(shutil, "which", lambda name: None)
    with pytest.raises(SlicerError, match="glibc >= 2.38"):
        choose_runtime(u1, app)
    assert choose_runtime(u1, app, Path("/usr/bin/orca-slicer")) == "host"  # native install
    monkeypatch.setenv("LUREGEN_SLICER_RUNTIME", "host")
    assert choose_runtime(u1, app) == "host"


def test_docker_prefix(tmp_path: Path):
    cmd = docker_prefix("img:1", [tmp_path, tmp_path / "."], tmp_path)
    assert cmd[:4] == ["docker", "run", "--rm", "--init"]
    mount = tmp_path.resolve()
    assert cmd.count(f"{mount}:{mount}") == 1
    assert cmd[-1] == "img:1"


def test_slice_rejects_non_stl(u1, tmp_path: Path):
    model = tmp_path / "head.3mf"
    model.write_text("", encoding="utf-8", newline="\n")
    with pytest.raises(SlicerError, match="feed STL"):
        slice_stl(u1, model, tmp_path / "out")


@pytest.mark.parametrize("windows", [False, True])
def test_slice_with_fake_slicer(u1, tmp_path: Path, monkeypatch, windows: bool):
    fake = make_fake_slicer(tmp_path)
    monkeypatch.setattr(orca, "is_windows", lambda: windows)
    monkeypatch.setenv("LUREGEN_SLICER", str(fake))
    monkeypatch.setenv("LUREGEN_SLICER_RUNTIME", "host")
    stl = tmp_path / "head.stl"
    stl.write_text("solid x\nendsolid x\n", encoding="utf-8", newline="\n")
    result = slice_stl(u1, stl, tmp_path / "out")
    assert result.ok, result.log.read_text(encoding="utf-8")
    assert result.gcode == tmp_path / "out" / "head.gcode"
    assert result.result["error_string"] == "Success."
    log = result.log.read_text(encoding="utf-8")
    assert "--enable-prime-tower=0" in log
    assert not list((tmp_path / "out").glob(".slice-*"))
    seen = json.loads((tmp_path / "out" / "machine-seen.json").read_text(encoding="utf-8"))
    # The Windows build gets a machine profile without the key that crashes it.
    assert ("printer_extruder_id" in seen) is not windows


@pytest.mark.integration
def test_real_slice_of_a_cube(tmp_path: Path):
    """Downloads the pinned AppImage on first run (~200 MB) and slices a 20 mm cube."""
    import trimesh

    from luregen.fab.printer.verify import parse_gcode

    cube = trimesh.creation.box(extents=(20, 20, 20))
    cube.apply_translation((0, 0, 10))
    stl = tmp_path / "cube.stl"
    cube.export(stl)
    result = slice_stl(load_machine(U1), stl, tmp_path / "out")
    assert result.ok, result.log.read_text(encoding="utf-8")[-2000:]
    summary = parse_gcode(result.gcode)
    assert summary.layer_count == 100
    assert summary.config["enable_prime_tower"] == "0"
    assert summary.filament_g == pytest.approx(20**3 / 1000 * 1.27, rel=0.05)
