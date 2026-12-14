"""The repo is a Claude Code marketplace with two plugins and one project skill (#141).

- `plugins/vectorcraft-workflows/`: general skills (any router, VectorCraft MCP). They must not
  depend on this shop's data.
- `plugins/fabkit-shop/`: this shop's skills. Its `kb` and `spec` are symlinks to the repo's
  folders; Claude Code copies a symlink's target into the plugin cache when the target is
  elsewhere in the same marketplace, so the installed plugin carries a snapshot of both.
- `.claude/skills/lure-design/`: a project skill, because it needs the `fab` code of a checkout.

`claude plugin validate .` is the reference check; these tests repeat the rules it applies
that matter here (manifest fields, names, relative sources, skill frontmatter) so CI catches a
broken plugin without the Claude Code CLI, and they check that every path a skill names exists
inside what gets installed.
"""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
MARKETPLACE = REPO / ".claude-plugin" / "marketplace.json"
PLUGINS = {
    "vectorcraft-workflows": ["acrylic-engrave", "layered-sign"],
    "fabkit-shop": ["shop-kb", "gcode-review", "fusion-cam"],
}
PROJECT_SKILLS = ["lure-design"]
# Repo folders the shop plugin ships, as symlinks into the plugin directory.
SHOP_LINKS = ["kb", "spec"]

# (where the skill lives, skill name) for every skill in the repo.
ALL_SKILLS = [(REPO / "plugins" / p / "skills", s) for p, skills in PLUGINS.items() for s in skills]
ALL_SKILLS += [(REPO / ".claude" / "skills", s) for s in PROJECT_SKILLS]
SKILL_IDS = [s for _, s in ALL_SKILLS]

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MARKET_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
RESERVED_PREFIXES = ("claude-", "anthropic-", "anthropics-", "cc-plugin-")
RESERVED = {"claude", "anthropic", "anthropics", "claude-code", "claude-mods"}
# Frontmatter keys Claude Code reads for a skill; anything else is ignored there and refused by
# other skill hosts, so a typo would silently drop a setting.
SKILL_KEYS = {
    "name", "description", "when_to_use", "argument-hint", "arguments",
    "disable-model-invocation", "user-invocable", "allowed-tools", "disallowed-tools",
    "model", "effort", "context", "agent", "background", "hooks", "paths", "shell",
    "metadata", "license", "compatibility",
}  # fmt: skip
# Paths a skill names in backticks: repo data (`kb/…`, `spec/…`, `docs/…`, `README.md`) and
# plugin files (`${CLAUDE_PLUGIN_ROOT}/…`, possibly inside a quoted command).
DATA_PATH = re.compile(r"`((?:kb|spec|docs)/[^`\s*<>…]+|README\.md)`")
PLUGIN_PATH = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^`\s\"*<>…]+)")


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


def test_marketplace_lists_each_plugin_folder():
    market = _json(MARKETPLACE)
    assert MARKET_NAME.match(market["name"]) and ".." not in market["name"]
    assert market["owner"]["name"] and market["description"]
    entries = {e["name"]: e for e in market["plugins"]}
    assert list(entries) == list(PLUGINS)
    for name, entry in entries.items():
        # Relative sources resolve from the marketplace root, start with "./" and stay inside.
        assert entry["source"] == f"./plugins/{name}" and ".." not in entry["source"]
        assert entry["description"]
        assert "version" not in entry, "version lives in plugin.json only, if anywhere"


def test_repo_root_is_not_a_plugin():
    """The root is only the marketplace: installing a plugin must not ship the monorepo."""
    assert not (REPO / ".claude-plugin" / "plugin.json").exists()
    for name in (
        "skills",
        "commands",
        "agents",
        "hooks",
        "output-styles",
        ".mcp.json",
        ".lsp.json",
    ):
        assert not (REPO / name).exists(), name


@pytest.mark.parametrize("plugin", list(PLUGINS))
def test_plugin_manifest(plugin):
    root = REPO / "plugins" / plugin
    manifest = _json(root / ".claude-plugin" / "plugin.json")
    assert manifest["name"] == plugin
    _check_name(plugin)
    assert manifest["description"] and manifest["author"]["name"]
    assert manifest["repository"].startswith("https://github.com/")
    # A fixed version holds users on it until it changes; without one, updates follow the
    # commit, which is what a plugin that ships kb/spec data needs.
    assert "version" not in manifest
    # Components come from the default layout: no key points elsewhere.
    for key in ("skills", "commands", "agents", "hooks", "mcpServers"):
        assert key not in manifest, f"{key}: the plugin relies on the default layout"
    assert sorted(p.name for p in (root / "skills").iterdir()) == sorted(PLUGINS[plugin])
    allowed = {
        ".claude-plugin",
        "skills",
        "scripts",
        *(SHOP_LINKS if plugin == "fabkit-shop" else []),
    }
    extra = {p.name for p in root.iterdir()} - allowed
    assert not extra, f"unexpected files at the plugin root: {extra}"


@pytest.mark.parametrize("name", SHOP_LINKS)
def test_shop_plugin_links_repo_data(name):
    """kb/ and spec/ ship as relative symlinks to the repo folders, never as copies."""
    link = REPO / "plugins" / "fabkit-shop" / name
    if not link.is_symlink():
        pytest.skip("symlinks not checked out (Windows without core.symlinks)")
    assert os.readlink(link).replace("\\", "/") == f"../../{name}"
    assert link.resolve() == (REPO / name).resolve()


def test_project_skills_present():
    assert sorted(p.name for p in (REPO / ".claude" / "skills").iterdir()) == PROJECT_SKILLS


@pytest.mark.parametrize(("where", "skill"), ALL_SKILLS, ids=SKILL_IDS)
def test_skill_frontmatter(where, skill):
    fields, body = _frontmatter(where / skill / "SKILL.md")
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


@pytest.mark.parametrize(("where", "skill"), ALL_SKILLS, ids=SKILL_IDS)
def test_skill_paths_exist(where, skill):
    """Every path a skill names exists in what it can actually reach once installed."""
    _, body = _frontmatter(where / skill / "SKILL.md")
    data = DATA_PATH.findall(body)
    plugin_files = PLUGIN_PATH.findall(body)
    if where.parent.name == "vectorcraft-workflows":
        # General skills: no shop data, only their own plugin's files.
        assert not data, f"a general skill names shop data: {data}"
        assert plugin_files, "the VectorCraft skills run the plugin's SVG scripts"
    else:
        assert data, "a shop skill should point at the data it uses"
        # Shop skills read kb/ and spec/ from a checkout or the plugin's snapshot; both have
        # the repo's layout, so checking the repo covers both.
        missing = [p for p in data if not (REPO / p).exists()]
        assert not missing, missing
    if plugin_files:
        root = where.parent
        assert root.parent.name == "plugins", "${CLAUDE_PLUGIN_ROOT} only exists in a plugin"
        missing = [p for p in plugin_files if not (root / p).exists()]
        assert not missing, missing


def test_plugins_need_nothing_gitignored():
    """A marketplace install is a git clone: the plugins must not need ignored files."""
    tracked = [".claude-plugin/marketplace.json"]
    for plugin, skills in PLUGINS.items():
        tracked.append(f"plugins/{plugin}/.claude-plugin/plugin.json")
        tracked += [f"plugins/{plugin}/skills/{s}/SKILL.md" for s in skills]
    tracked += [f"plugins/fabkit-shop/{name}" for name in SHOP_LINKS]
    tracked += [f".claude/skills/{s}/SKILL.md" for s in PROJECT_SKILLS]
    try:
        out = subprocess.run(
            ["git", "check-ignore", "--no-index", *tracked],
            cwd=REPO,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except FileNotFoundError:
        pytest.skip("git not installed")
    assert out.stdout.strip() == ""
