---
name: java-incident
description: Finds the cause of a Java crash or hang from a stack trace, log, thread dump, GC log or hs_err file, and links it to the code and recent commits. Use for exceptions such as NoSuchMethodError, NullPointerException or OutOfMemoryError, for deadlocks, stuck threads, long GC pauses and JVM crashes, or when someone pastes a Java stack trace.
---

# Java incident

Turn the evidence into a cause, the code behind it and the next check. The script reads files only and works offline.

## Run it

Work from the project folder:

```
python "${CLAUDE_SKILL_DIR}/scripts/run.py" triage_incident --evidence <file> --repo-path .
```

- Use `python3` if `python` is missing. Python 3.10 or newer is needed, with no packages.
- `--evidence -` reads a pasted stack trace from standard input.
- For files outside the current folder, put `--root <folder>` before the first command.
- With `--repo-path`, it also runs read-only `git` commands to find recent commits near the failure.
- `--list` shows every command and `help <command>` shows its options.

## Choose the command

| Evidence | Command |
|---|---|
| Stack trace, or not sure | `triage_incident --evidence <file>` |
| Large application log | `triage_scan_log --evidence <file>` |
| Logs from before and after a release | `triage_compare_logs`, see `help triage_compare_logs` |
| Thread dump, hang or deadlock | `triage_thread_dump --evidence <file>` |
| GC log, memory or pauses | `triage_gc_log --evidence <file>` |
| `hs_err_pid*.log` | `triage_hs_err --evidence <file>` |
| NoSuchMethodError, ClassNotFoundException | `triage_which_jar` and `triage_member_check` on the deployed lib folder, WAR or jar |
| UnsupportedClassVersionError | `triage_class_version --path <jar or folder>` |

## Explain the result

- Give the likely cause first, then the evidence for it, then the one check that would prove or disprove it.
- Keep the script's confidence. If it says "No known pattern", say so and reason from the code.
- A recent commit near the failure is a lead, not proof. Never present a person as the cause.
- One thread dump shows a moment. For a hang, ask for three dumps taken ten seconds apart.
- "Live checks" lines are tool names from a separate server. If the user does not have it, give the matching `jcmd` command.
- Known secret formats are masked in the output, but check before the user shares a report.
- For a write-up, add `+ triage_report --title "<title>"` to the same run.
