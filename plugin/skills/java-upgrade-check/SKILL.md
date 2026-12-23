---
name: java-upgrade-check
description: Finds what blocks a Java or Spring Boot upgrade and writes a step-by-step plan with effort. Use when someone wants to move to Java 17 or 21, Spring Boot 3 or 4, or from javax to jakarta, asks whether a Spring Boot version is still supported, or shares a pom.xml or build.gradle and asks how hard the upgrade is.
---

# Java upgrade check

Scan the project with the bundled script, then explain the result. The script reads files only. It never builds the project or changes it, and it does not use the network.

## Run it

Work from the project folder:

```
python "${CLAUDE_SKILL_DIR}/scripts/run.py" upgrade_scan_project --repo-path . --target-java 21 --target-boot 4.1 + upgrade_findings --repo-path . --severity blocker
```

- Use `python3` if `python` is missing. Python 3.10 or newer is needed, with no packages.
- `+` runs several commands in one go. Later commands reuse the first scan, so keep them together.
- For a project outside the current folder, put `--root <folder>` before the first command.
- `--target-java` is 17 or 21. `--target-boot` can be `3.5`, `4.1` or `4.2`. Leave it out for a plain Java project.
- With only a `pom.xml` or `build.gradle`, put it in an empty folder and scan that. Say that the source code was not checked.
- `--list` shows every command and `help <command>` shows its options.

## Choose the target

1. Read the current versions first. From Spring Boot 2, plan 3.5 first and 4 as a second step. Do not plan a target lower than the current version.
2. Free security fixes for Spring Boot 3.5 ended on 30 June 2026. Check https://spring.io/projects/spring-boot#support for newer dates if you can.

## Go deeper when it helps

| Question | Command |
|---|---|
| What does a finding mean, and how is it fixed? | `upgrade_explain --rule-id <id>` |
| Which libraries need a newer version? | `upgrade_check_dependencies --repo-path .` |
| Which properties were renamed or removed? | `upgrade_check_properties --repo-path . --target-boot 3.5` |
| Will the JVM options still work? | `upgrade_check_jvm_flags --repo-path .` |
| What is the order of work? | `upgrade_plan --repo-path . --target-java 21 --target-boot 3.5` |
| A plan to share with the team | `upgrade_report --repo-path .` prints Markdown. Add `--save` only if the user wants a file. |

## Explain the result

- Lead with the answer: how big the job is and the two or three things that block it.
- Give the file and line for each blocker, and open the code before proposing a fix.
- Repeat everything under "Not checked". An empty Maven cache or versions set by a BOM leave gaps, and a clean scan with gaps is not a clean project.
- The effort figure is a planning estimate, not a quote.
- Passing tests are not proof. JSON output, access rules, error pages and GraphQL can change while every test stays green. Suggest recording the important responses before the upgrade and comparing them after each step.
- Suggested OpenRewrite recipe names come with their own licences. Tell the user to check the licence before using them on paid work.
- Change project files only if the user asks.
