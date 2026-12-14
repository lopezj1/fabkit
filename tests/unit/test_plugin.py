"""The repo root is a Claude Code plugin and its own marketplace (#141).

`claude plugin validate .` is the reference check; these tests repeat the rules it applies
that matter here (manifest fields, names, the "./" source, skill frontmatter) so CI catches a
broken plugin without the Claude Code CLI, and they check that every repo path a skill
names still exists, so a kb/spec move can't silently break a skill.
"""

import json
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
PLUGIN_DIR = REPO / ".claude-plugin"
SKILLS_DIR = REPO / "skills"
SKILLS = [
    "shop-kb",
    "gcode-review",
    "lure-design",
    "fusion-cam",
    "layered-sign",
    "cnc-engrave-cutout",
]

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MARKET_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
RESERVED_PREFIXES = ("claude-", "anthropic-", "anthropics-", "cc-plugin-")
RESERVED = {"claude", "anthropic", "claude-code"}
# Frontmatter keys Claude Code reads for a skill; anything else is ignored there and refused by
# other skill hosts, so a typo would silently drop a setting.
SKILL_KEYS = {
    "name", "description", "when_to_use", "argument-hint", "arguments",
    "disable-model-invocation", "user-invocable", "allowed-tools", "disallowed-tools",
    "model", "effort", "context", "agent", "background", "hooks", "paths", "shell",
    "metadata", "license", "compatibility",
}  # fmt: skip
# Repo paths a skill may name in backticks: `kb/…`, `spec/…`, `docs/…`, `README.md`.
REPO_PATH = re.compile(r"`((?:kb|spec|docs)/[^`\s*<>…]+|README\.md)`")


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _frontmatter(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path}: frontmatter must open on line 1"
    head, sep, body = text[4:].partition("\n---\n")
    assert sep, f"{path}: frontmatter is not closed"
    fields = {}
    for line in head.splitlines():
        key, colon, value = line.partition(":")
        assert colon and key == key.strip(), f"{path}: not a simple 'key: value' line: {line!r}"
        fields[key] = value.strip()
    return fields, body


def _check_name(name: str) -> None:
    assert KEBAB.match(name), name
    assert name not in RESERVED and not name.startswith(RESERVED_PREFIXES), name


def test_plugin_manifest():
    plugin = _json(PLUGIN_DIR / "plugin.json")
    _check_name(plugin["name"])
    assert plugin["description"] and isinstance(plugin["version"], str)
    assert plugin["author"]["name"]
    assert plugin["repository"].startswith("https://github.com/")
    # Skills come from the default skills/ folder: no component key points elsewhere.
    for key in ("skills", "commands", "agents", "hooks", "mcpServers"):
        assert key not in plugin, f"{key}: the plugin relies on the default layout"


def test_marketplace_lists_the_repo_root():
    market = _json(PLUGIN_DIR / "marketplace.json")
    assert MARKET_NAME.match(market["name"]) and ".." not in market["name"]
    assert market["owner"]["name"] and market["description"]
    (entry,) = market["plugins"]
    plugin = _json(PLUGIN_DIR / "plugin.json")
    assert entry["name"] == plugin["name"]
    # Relative sources resolve from the marketplace root and must start with "./".
    assert entry["source"] == "./"
    assert (REPO / entry["source"] / ".claude-plugin" / "plugin.json").is_file()


def test_root_has_no_stray_plugin_components():
    """Claude Code auto-loads these from a plugin root; none of them are meant to ship."""
    for name in ("commands", "agents", "hooks", "output-styles", ".mcp.json", ".lsp.json"):
        assert not (REPO / name).exists(), name


def test_skills_present():
    assert sorted(p.name for p in SKILLS_DIR.iterdir()) == sorted(SKILLS)


@pytest.mark.parametrize("skill", SKILLS)
def test_skill_frontmatter(skill):
    fields, body = _frontmatter(SKILLS_DIR / skill / "SKILL.md")
    assert set(fields) <= SKILL_KEYS, set(fields) - SKILL_KEYS
    assert fields["name"] == skill
    _check_name(skill)
    desc = fields["description"]
    # The listing truncates description + when_to_use at 1536 characters and escapes <>.
    assert 50 < len(desc) <= 1024 and "<" not in desc and ">" not in desc
    # Keep every value a plain YAML scalar: ": " would make a mapping, " #" a comment, and a
    # leading indicator character changes the type.
    for value in fields.values():
        if len(value) > 1 and value[0] == value[-1] == '"':
            assert '"' not in value[1:-1] and "\\" not in value, value
            continue
        assert ": " not in value and " #" not in value, value
        assert not value or value[0] not in "'\"[]{}>|*&!%@`#,?:-", value
    assert body.lstrip().startswith("# ")


@pytest.mark.parametrize("skill", SKILLS)
def test_skill_paths_exist(skill):
    """Every kb/spec/docs path a skill names exists in the repo."""
    _, body = _frontmatter(SKILLS_DIR / skill / "SKILL.md")
    paths = REPO_PATH.findall(body)
    assert paths, "a skill should point at the repo data it uses"
    missing = [p for p in paths if not (REPO / p).exists()]
    assert not missing, missing


def test_plugin_needs_nothing_gitignored():
    """A marketplace install is a git clone: the plugin must not need ignored files."""
    tracked = [".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"]
    tracked += [f"skills/{s}/SKILL.md" for s in SKILLS]
    try:
        out = subprocess.run(
            ["git", "check-ignore", *tracked], cwd=REPO, capture_output=True, text=True
        )
    except FileNotFoundError:
        pytest.skip("git not installed")
    assert out.stdout.strip() == ""
