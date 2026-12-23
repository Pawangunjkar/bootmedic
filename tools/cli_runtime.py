"""
Command line for the BootMedic skills. Standard library only: no packages, no server, no network.

    python run.py --list                                    show the commands
    python run.py help <command>                            show one command's options
    python run.py [--root DIR] <command> --option value     run one command
    python run.py <command> ... + <command> ...             run several, sharing results

Files are only read, and only inside the current folder and any --root folder. A long
input such as a stack trace can be piped in: use "-" as the option's value.

Author: Pawan Gunjkar
"""

from __future__ import annotations

import asyncio
import inspect
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Callable

DROP = "\x00drop\x00"


class ToolAnnotations:
    """Placeholder for the annotations that the MCP edition of these tools declares."""

    def __init__(self, **values: Any) -> None:
        self.values = values


class _Threads:
    @staticmethod
    async def run_sync(work: Callable[[], Any]) -> Any:
        return work()


class anyio:  # noqa: N801 - keeps the shared tool code unchanged
    to_thread = _Threads


class Registry:
    """Collects the commands that each tool module declares."""

    def __init__(self) -> None:
        self.tools: dict[str, Callable[..., Any]] = {}

    def tool(self, **_: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def keep(fn: Callable[..., Any]) -> Callable[..., Any]:
            self.tools[fn.__name__] = fn
            return fn

        return keep

    def resource(self, *_: Any, **__: Any) -> Callable[[Any], Any]:
        """The MCP edition also publishes documents. The command line does not need them."""
        return lambda fn: fn


HIDDEN = {"job_id", "session_name"}  # options that only the MCP edition can use


def which(program: str, *_: Any, **__: Any) -> str | None:
    """Find a program on PATH only. Python on Windows also looks in the current folder, which is the project."""
    if os.path.dirname(program):
        return program if os.path.isfile(program) else None
    endings = ("",) if os.name != "nt" or os.path.splitext(program)[1] else (".exe", ".cmd", ".bat")
    here = os.path.realpath(os.getcwd())
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        if not os.path.isabs(folder) or os.path.realpath(folder) == here:
            continue
        for ending in endings:
            path = os.path.join(folder, program + ending)
            if os.path.isfile(path) and os.access(path, os.X_OK):
                return path
    return None


def flag(name: str) -> str:
    return "--" + name.replace("_", "-")


def quote(value: Any) -> str:
    text = str(value)
    if re.fullmatch(r"[\w./:\\,=@+-]+", text) and text not in ("+", "-"):
        return text
    return '"' + text.replace('"', '\\"') + '"'


def render_call(tool: str, args: dict[str, Any], hints: dict[str, str], optional: set[str], known: Any) -> str:
    """Render a follow-up command. Commands that this edition does not have are dropped."""
    if tool.startswith(("upgrade_", "jpa_", "triage_")) and tool not in known:
        return DROP
    if tool == "db_status":
        return DROP
    if tool == "db_query":  # the MCP edition hands these to a database server; here the user runs them
        values = args.get("params_json") or ""
        return f"{args.get('sql') or '<sql>'};" + (f"   -- example values: {values}" if values else "")
    parts = [tool]
    for key, value in args.items():
        empty = value is None or value == ""
        if empty and key in optional:
            continue
        if empty:
            parts.append(f"{flag(key)} {hints.get(key, f'<{key}>')}")
        elif isinstance(value, bool):
            parts.append(flag(key) if value else f"{flag(key)} false")
        else:
            parts.append(f"{flag(key)} {quote(value)}")
    return " ".join(parts)


def tidy(text: str) -> str:
    """Remove dropped follow-ups and renumber what is left."""
    out: list[str] = []
    number = 0
    for line in text.splitlines():
        if line.strip() == "Next":
            number = 0
        if DROP in line:
            continue
        step = re.match(r"^(\s+)\d+\. (.*)$", line)
        if step and out and any(x.strip() == "Next" for x in out[-12:]):
            number += 1
            line = f"{step[1]}{number}. {step[2]}"
        out.append(line)
    while out and out[-1].strip() in ("", "Next"):
        out.pop()
    return "\n".join(out)


def convert(raw: str, default: Any, annotation: str) -> Any:
    if isinstance(default, bool) or annotation == "bool":
        if raw.lower() in ("true", "yes", "1"):
            return True
        if raw.lower() in ("false", "no", "0"):
            return False
        raise SystemExit(f"Expected true or false, got {raw!r}")
    if isinstance(default, int) or annotation == "int":
        try:
            return int(raw)
        except ValueError:
            raise SystemExit(f"Expected a whole number, got {raw!r}") from None
    if isinstance(default, float) or annotation == "float":
        try:
            return float(raw)
        except ValueError:
            raise SystemExit(f"Expected a number, got {raw!r}") from None
    if raw == "-":
        return sys.stdin.buffer.read().decode("utf-8", errors="replace")
    return raw


def parse(fn: Callable[..., Any], argv: list[str]) -> dict[str, Any]:
    params = {n: p for n, p in inspect.signature(fn).parameters.items() if n not in HIDDEN}
    values: dict[str, Any] = {}
    i = 0
    while i < len(argv):
        token = argv[i]
        if not token.startswith("--"):
            raise SystemExit(f"{fn.__name__}: unexpected {token!r}. Options look like --option value.")
        name, has_value, inline = token[2:].partition("=")
        name = name.replace("-", "_")
        if name not in params:
            raise SystemExit(f"{fn.__name__} has no option {token.split('=')[0]}. It has: {', '.join(flag(p) for p in params)}")
        param = params[name]
        is_bool = isinstance(param.default, bool) or str(param.annotation) == "bool"
        if has_value:
            raw = inline
        elif is_bool and (i + 1 >= len(argv) or argv[i + 1].startswith("--")):
            raw = "true"
        elif i + 1 < len(argv):
            i += 1
            raw = argv[i]
        else:
            raise SystemExit(f"{fn.__name__}: {token} needs a value.")
        values[name] = convert(raw, param.default, str(param.annotation))
        i += 1
    missing = [flag(n) for n, p in params.items() if p.default is inspect.Parameter.empty and n not in values]
    if missing:
        raise SystemExit(f"{fn.__name__} needs {', '.join(missing)}. Run: help {fn.__name__}")
    return values


def show_help(fn: Callable[..., Any]) -> str:
    lines = [fn.__name__, "", inspect.cleandoc(fn.__doc__ or ""), "", "Options:"]
    for name, p in inspect.signature(fn).parameters.items():
        if name in HIDDEN:
            continue
        need = "required" if p.default is inspect.Parameter.empty else f"default {p.default!r}"
        lines.append(f"  {flag(name)}  ({need})")
    return "\n".join(lines)


def main(prefix: str, build: Callable[[], Registry]) -> int:
    """Set safe defaults, load the tools and run the requested commands."""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    shutil.which = which  # type: ignore[assignment]
    argv = sys.argv[1:]
    roots = [str(Path.cwd())]
    while argv and (argv[0] == "--root" or argv[0].startswith("--root=")):
        if argv[0] == "--root":
            if len(argv) < 2:
                raise SystemExit("--root needs a folder.")
            roots.append(str(Path(argv[1]).expanduser().resolve()))
            argv = argv[2:]
        else:
            roots.append(str(Path(argv[0].split("=", 1)[1]).expanduser().resolve()))
            argv = argv[1:]

    home = Path.home() / ".bootmedic"
    os.environ[f"{prefix}_ALLOWED_ROOTS"] = os.pathsep.join(roots)
    os.environ[f"{prefix}_ALLOW_BUILD"] = "false"
    os.environ[f"{prefix}_ALLOW_BUILD_TOOLS"] = "false"
    for name in ("WORK", "REPORT", "CACHE"):
        os.environ[f"{prefix}_{name}_DIR"] = str(home / name.lower())

    tools = build().tools
    if not argv or argv[0] in ("--list", "--help", "-h"):
        print(__doc__.strip().split("Author:")[0].rstrip() + "\n\nCommands:")
        for name, fn in tools.items():
            print(f"  {name:<28} {(fn.__doc__ or '').strip().splitlines()[0]}")
        return 0
    if argv[0] == "help":
        if len(argv) < 2 or argv[1] not in tools:
            raise SystemExit(f"Commands: {', '.join(tools)}")
        print(show_help(tools[argv[1]]))
        return 0

    groups: list[list[str]] = [[]]
    for token in argv:
        if token == "+":
            groups.append([])
        else:
            groups[-1].append(token)
    jobs = []
    for group in groups:
        if not group or group[0] not in tools:
            raise SystemExit(f"Unknown command {group[0] if group else ''!r}. Commands: {', '.join(tools)}")
        jobs.append((tools[group[0]], parse(tools[group[0]], group[1:])))

    failed = False
    for n, (fn, values) in enumerate(jobs):
        if n:
            print("\n" + "=" * 60 + "\n")
        result = fn(**values)
        if inspect.isawaitable(result):
            result = asyncio.run(_await(result))
        text = tidy(str(result))
        failed = failed or text.startswith("❌")
        print(text)
    return 1 if failed else 0


async def _await(value: Any) -> Any:
    return await value
