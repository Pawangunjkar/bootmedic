"""
Copy the read-only parts of the three Java MCP servers into the BootMedic skills.

    python tools/build_plugin.py [folder that holds the three repositories]

Change the tools in their own repositories, then run this again. Never edit
plugin/skills/*/scripts by hand.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugin" / "skills"
MAX_BYTES = 250 * 1024  # the plugin directory holds larger files for a manual review

# Everything that serves MCP or runs Maven stays out of the plugin.
SERVER_ONLY = {"__main__.py", "server.py", "prompts.py"}
TOOLS = {
    "java-upgrade-check": {
        "repo": "java-upgrade-planner-mcp",
        "source": "java_upgrade_planner_mcp",
        "package": "upgrade_planner",
        "prefix": "UPGRADE",
        "context": "UpgradeContext",
        "skip": SERVER_ONLY
        | {"job_tools.py", "jobs.py", "rewrite.py", "rewrite_tools.py", "verify_tools.py", "workcopy.py",
           "buildlog.py", "surefire.py", "evidence.py", "boot4_map.json"},
        "register": ["scan_tools", "plan_tools", "report_tools"],
        "hide": [],
    },
    "java-database-speed": {
        "repo": "jpa-sql-analyzer-mcp",
        "source": "jpa_sql_analyzer_mcp",
        "package": "sql_analyzer",
        "prefix": "JPA",
        "context": "JpaContext",
        "skip": SERVER_ONLY,
        "register": ["analyze_tools", "log_tools", "mapping_tools", "db_tools", "fix_tools"],
        "hide": [],
    },
    "java-incident": {
        "repo": "java-incident-triage-mcp",
        "source": "java_incident_triage_mcp",
        "package": "incident_triage",
        "prefix": "TRIAGE",
        "context": "TriageContext",
        "skip": SERVER_ONLY,
        "register": ["incident_tools", "parse_tools", "classify_tools", "code_tools", "classpath_tools"],
        "hide": [],
    },
}

RUN_PY = '''"""BootMedic command line for the {skill} skill. Run with --list to see the commands."""

import sys

sys.dont_write_bytecode = True

if sys.version_info < (3, 10):
    raise SystemExit("BootMedic needs Python 3.10 or newer. This is " + sys.version.split()[0])

import cli_runtime


def build():
    from {package}.context import {context}
{imports}
    registry = cli_runtime.Registry()
    ctx = {context}.from_env()
{calls}
    COMMANDS.update(registry.tools)
    return registry


from {package}.hints import COMMANDS

if __name__ == "__main__":
    raise SystemExit(cli_runtime.main("{prefix}", build))
'''

CALL = '''COMMANDS: dict[str, Any] = {}


def call(tool: str, **args: Any) -> str:
    """Render a follow-up command, with a labelled hint for each value the tool cannot know."""
    return render_call(tool, args, _HINTS, _OPTIONAL, COMMANDS)


'''


# Wording that only makes sense when the MCP servers are installed.
WORDING = [
    ("Generate exact db-mcp (`db_query`) EXPLAIN", "Write the EXPLAIN"),
    ("index-lookup calls for a SQL query", "index-lookup queries for a SQL query"),
    ("and exact db-mcp EXPLAIN calls", "and the EXPLAIN queries to run"),
    ("Database evidence (db-mcp)", "Database evidence (run these on your database)"),
    ("Database Checks to Run (db-mcp)", "Database Checks to Run"),
    ("generate EXPLAIN call for db-mcp", "write the EXPLAIN query"),
    ('"db-mcp", "db-mcp"', '"database", "database"'),
    ("via db-mcp", "on the database"),
    ("<db-mcp session>", "<database>"),
    ("db-mcp `db_query` JSON output", "query result as JSON"),
    ('"db-mcp ', '"'),
    ("<db_query output>", "<file with the query output>"),
    ("db-mcp", "database"),
    ("never run via db_execute", "never run directly in production"),
    ("never execute DDL through db_execute (apply", "never run index changes directly in production (apply"),
    ("jpa_explain_request -> db_query -> jpa_analyze_plan", "jpa_explain_request, then jpa_analyze_plan"),
    ("a single db_query call cannot hold", "must run in one session"),
    ("<db_query index-list output>", "<file with the index list>"),
    ("Ported from java-incident-triage-mcp.\n", ""),
    ("Ported from appserver-mcp.\n", ""),
    ("java-upgrade-planner-mcp", "bootmedic"),
    ("jpa-sql-analyzer-mcp", "bootmedic"),
    ("java-incident-triage-mcp", "bootmedic"),
    ("Live evidence (appserver-mcp)", "Live checks (tool names from the appserver-mcp server)"),
    (". Run `upgrade_list_recipes()` or configure UPGRADE_REWRITE_RECIPES.", ". Check the names on docs.openrewrite.org."),
    ("- No `upgrade_verify` job recorded yet.", "- Not run. This plan was made without building the project."),
    ("- No OpenRewrite dry-run job recorded yet.", "- Not run. This plan was made without building the project."),
    ("run upgrade_verify or build the module first", "build the module first"),
    ("upgrade_verify(..., target_java=17) compiles and passes tests.", "The full build passes its tests on Java 17."),
    ("upgrade_verify(..., target_java=21) compiles and passes all tests without JEP 451 warnings.",
     "The full build passes its tests on Java 21 without JEP 451 warnings."),
    ("upgrade_verify compiles and loads ApplicationContext", "the full build passes and the ApplicationContext loads"),
    ("Final `upgrade_verify` passes", "The final full build passes"),
]


def convert(text: str, cfg: dict, name: str) -> str:
    for old, new in WORDING:
        text = text.replace(old, new)
    text = text.replace(cfg["source"], cfg["package"])
    text = text.replace("import anyio\n", "from cli_runtime import anyio\n")
    text = text.replace("from mcp.types import ToolAnnotations\n", "from cli_runtime import ToolAnnotations\n")
    text = re.sub(r"\n    from mcp\.server\.fastmcp import FastMCP", "\n    from cli_runtime import Registry as FastMCP", text)
    text = re.sub(r"Author: Pawan Gunjkar \([^)]*\)", "Author: Pawan Gunjkar", text)
    env = cfg["prefix"] + "_ALLOWED_ROOTS"
    text = text.replace(f'"Add its parent folder to {env} to allow reading it."', '"Run again with --root <folder> first to allow it."')
    text = text.replace(f"is outside {env} (", "is outside the folders BootMedic may read (")
    text = text.replace(f"no UNC root is in {env}", "no network folder was given with --root")
    text = text.replace(f"inside {env}", "inside the current folder or a --root folder")
    text = text.replace("Set TRIAGE_ALLOW_BUILD_TOOLS=true to let Maven resolve the real tree",
                        "Run `mvn dependency:tree -Dverbose` to see the real tree")
    text = re.sub(r"\n +Runs `mvn dependency:tree -Dverbose` ONLY when `TRIAGE_ALLOW_BUILD_TOOLS=true`\.", "", text)
    if name == "hints.py":
        text, n = re.subn(r"def call\(tool: str, \*\*args: Any\) -> str:\n.*?(?=\ndef |\Z)", lambda _: CALL.rstrip("\n") + "\n\n", text, flags=re.S)
        assert n == 1, "hints.call not found"
        text = text.replace("from typing import Any, Optional\n", "from typing import Any, Optional\n\nfrom cli_runtime import render_call\n")
        assert "render_call\n" in text
    if name == "boot4.py":
        old = '    targets = json.loads(_MAP_FILE.read_text(encoding="utf-8"))["targets"]\n'
        assert old in text
        text = text.replace(old, "    targets = _read_map()\n")
        text = text.replace('_MAP_FILE = Path(__file__).resolve().parents[1] / "data" / "boot4_map.json"\n',
                            '_MAP_DIR = Path(__file__).resolve().parents[1] / "data" / "boot4_map"\n\n\n'
                            'def _read_map() -> dict:\n'
                            '    """Join the map files. They are split so that each one stays small enough to review."""\n'
                            '    targets: dict = {}\n'
                            '    for part in sorted(_MAP_DIR.glob("*.json")):\n'
                            '        data = json.loads(part.read_text(encoding="utf-8"))\n'
                            '        targets.setdefault(data["boot"], {}).setdefault(data["section"], {}).update(data["entries"])\n'
                            '    return targets\n')
        assert "_MAP_FILE" not in text
    return text


def split_map(src: Path, dest: Path) -> None:
    dest.mkdir(parents=True)
    for boot, sections in json.loads(src.read_text(encoding="utf-8"))["targets"].items():
        for section, entries in sections.items():
            items, part, chunk, size = list(entries.items()), 1, {}, 0
            for i, (key, value) in enumerate(items):
                chunk[key] = value
                size += len(json.dumps({key: value})) + 4
                if size > MAX_BYTES * 0.8 or i == len(items) - 1:
                    out = dest / f"{boot}-{section}-{part}.json"
                    out.write_text(json.dumps({"boot": boot, "section": section, "entries": chunk}, indent=0) + "\n",
                                   encoding="utf-8", newline="\n")
                    part, chunk, size = part + 1, {}, 0


def build(repos: Path) -> None:
    for skill, cfg in TOOLS.items():
        src = repos / cfg["repo"] / "src" / cfg["source"]
        scripts = SKILLS / skill / "scripts"
        if scripts.exists():
            shutil.rmtree(scripts)
        for path in sorted(src.rglob("*")):
            if path.is_dir() or "__pycache__" in path.parts or path.name in cfg["skip"]:
                continue
            out = scripts / cfg["package"] / path.relative_to(src)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(convert(path.read_text(encoding="utf-8"), cfg, path.name), encoding="utf-8", newline="\n")
        if (src / "data" / "boot4_map.json").is_file():
            split_map(src / "data" / "boot4_map.json", scripts / cfg["package"] / "data" / "boot4_map")
        shutil.copyfile(ROOT / "tools" / "cli_runtime.py", scripts / "cli_runtime.py")
        imports = "".join(f"    from {cfg['package']}.{m} import register_{m}\n" for m in cfg["register"])
        calls = "".join(f"    register_{m}(registry, ctx)\n" for m in cfg["register"])
        (scripts / "run.py").write_text(
            RUN_PY.format(skill=skill, package=cfg["package"], context=cfg["context"], prefix=cfg["prefix"],
                          imports=imports, calls=calls.rstrip("\n")),
            encoding="utf-8", newline="\n")
        files = [p for p in scripts.rglob("*") if p.is_file()]
        big = [p.name for p in files if p.stat().st_size > MAX_BYTES]
        assert not big, f"too large for the directory: {big}"
        gone = [f"{p.name}: {m}" for p in files if p.suffix == ".py"
                for m in re.findall(r"upgrade_(?:verify|rewrite_dry_run|job_status|show_diff|list_recipes)\b(?!')", p.read_text(encoding="utf-8"))]
        assert not gone, f"mentions commands the plugin does not have: {gone}"
        left = [p.name for p in files if p.suffix == ".py" and re.search(r"^\s*(import|from) (mcp|anyio|starlette|uvicorn)\b", p.read_text(encoding="utf-8"), re.M)]
        assert not left, f"still needs a package: {left}"
        print(f"{skill}: {len(files)} files, {sum(p.stat().st_size for p in files) // 1024} KB")


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent)
