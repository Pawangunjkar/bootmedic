"""
Next-step call hints and text formatting helpers.

Author: Pawan Gunjkar

Renders the "Next" tool calls that end every output. A value the tool knows is
filled in; a value it cannot know is shown as a labelled <hint>, never as "..."
or a dummy placeholder.
"""

from __future__ import annotations

from typing import Any, Optional

from cli_runtime import render_call

_HINTS = {
    "repo_path": "<repository folder>",
    "module": "<module name>",
    "rule_id": "<rule id e.g. JKT-servlet>",
    "job_id": "<job id>",
    "recipes": "<comma-separated recipe ids>",
    "target_java": "<17 or 21>",
    "target_boot": "<Spring Boot target e.g. 3.4>",
    "evidence": "<build log text or file>",
    "path": "<surefire-reports folder>",
    "file": "<file path in diff>",
}

_OPTIONAL = {"module", "target_boot", "file", "job_id"}


COMMANDS: dict[str, Any] = {}


def call(tool: str, **args: Any) -> str:
    """Render a follow-up command, with a labelled hint for each value the tool cannot know."""
    return render_call(tool, args, _HINTS, _OPTIONAL, COMMANDS)


def evidence_ref(source: str) -> Optional[str]:
    """The evidence path to repeat in a later call, or None when it was pasted text."""
    return None if not source or source == "text" else source


def plural(count: int, word: str, plural_word: str = "") -> str:
    return f"{count} {word if count == 1 else (plural_word or word + 's')}"


def clip(text: str, width: int) -> str:
    """Cut text to a table column, marking the cut with an ellipsis."""
    return text if len(text) <= width else text[: max(1, width - 1)] + "…"
