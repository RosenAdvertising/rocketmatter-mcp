"""Version, README anatomy and environment names stay consistent across files."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

from rocketmatter_mcp import __version__, server

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
VERSION = PROJECT["project"]["version"]
REGISTRY = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
(PACKAGE,) = REGISTRY["packages"]
COMMAND = [
    "run",
    "--locked",
    "--directory",
    "/absolute/path/to/rocketmatter-mcp",
    "rocketmatter-mcp",
]


def _block(heading: str, language: str) -> str:
    section = README.split(f"\n### {heading}\n", 1)[1].split("\n##", 1)[0]
    return section.split(f"```{language}\n", 1)[1].split("```", 1)[0]


def test_version_agrees_in_package_metadata_lockfile_and_changelog():
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    locked = next(
        package["version"]
        for package in lock["package"]
        if package["name"] == "rocketmatter-mcp"
    )
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    assert locked == VERSION
    release = re.search(r"(?m)^## (\S+)$", changelog)
    assert release is not None and release[1] == VERSION
    assert f"the {VERSION} behaviour described here" in README
    assert server.mcp.version == __version__ == VERSION
    assert json.loads(server.capabilities_resource())["version"] == VERSION
    assert REGISTRY["version"] == PACKAGE["version"] == VERSION
    assert (
        REGISTRY["name"] == "io.github.rosenadvertising/" + PROJECT["project"]["name"]
    )
    assert PACKAGE["registryType"] == "pypi"
    assert PACKAGE["identifier"] == PROJECT["project"]["name"]
    assert PACKAGE["transport"] == {"type": "stdio"}


def test_readme_opens_with_the_tagged_banner_and_ends_with_the_two_line_footer():
    lines = README.rstrip("\n").splitlines()

    assert lines[0].startswith(
        '<p align="center"><a href="https://rosenadvertising.com'
    )
    assert "utm_campaign=rocketmatter-mcp" in lines[0]
    assert lines[2] == "# Rocket Matter MCP server"
    plain = [re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line) for line in lines[-2:]]
    assert plain == [
        "Built and maintained by Rosen Advertising.",
        "Ask about hosting with DataLink.",
    ]
    assert "utm_campaign=rocketmatter-mcp" in lines[-1]


def test_readme_client_blocks_parse_and_run_the_packaged_command():
    assert "rocketmatter-mcp" in PROJECT["project"]["scripts"]
    for heading in ("Claude Desktop", "Cursor"):
        entry = json.loads(_block(heading, "json"))["mcpServers"]["rocketmatter"]
        assert entry == {"command": "uv", "args": COMMAND}
    # Parse the fourth client section by its documented configuration format.
    client_section = README.split("## Connect a client\n", 1)[1].split(
        "\n## Verify", 1
    )[0]
    headings = re.findall(r"(?m)^### (.+)$", client_section)
    assert len(headings) == 4
    assert f"~/.{headings[3].lower()}/config.toml" in client_section
    config = tomllib.loads(_block(headings[3], "toml"))
    assert config["mcp_servers"]["rocketmatter"] == {"command": "uv", "args": COMMAND}
    assert _block("Claude Code", "bash").strip() == (
        "claude mcp add rocketmatter -- uv " + " ".join(COMMAND)
    )


def test_readme_documents_every_environment_name_the_package_reads():
    read_by_code = set()
    for path in (ROOT / "rocketmatter_mcp").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and re.fullmatch(r"ROCKETMATTER_[A-Z_]+|PORT", node.value)
            ):
                read_by_code.add(node.value)
    documented = set(re.findall(r"`(ROCKETMATTER_[A-Z_]+|PORT)`", README))
    example = set(
        re.findall(
            r"(?m)^#?\s*(ROCKETMATTER_[A-Z_]+|PORT)=",
            (ROOT / ".env.example").read_text(encoding="utf-8"),
        )
    )

    registry = {item["name"]: item for item in PACKAGE["environmentVariables"]}
    assert read_by_code and read_by_code == documented == example == set(registry)
    for name in (
        "ROCKETMATTER_API_KEY",
        "ROCKETMATTER_CLIENT_ID",
        "ROCKETMATTER_CLIENT_SECRET",
    ):
        assert registry[name]["isRequired"] is True
        assert registry[name]["isSecret"] is True


def test_readme_relative_links_and_fragments_resolve():
    anchors = {
        re.sub(r"[^a-z0-9 -]", "", heading.lower()).replace(" ", "-")
        for heading in re.findall(r"(?m)^#{1,6} (.+)$", README)
    }
    for target in re.findall(r"\]\(([^)]+)\)", README):
        if target.startswith("#"):
            assert target[1:] in anchors, target
        elif "://" not in target:
            assert (ROOT / target).exists(), target
