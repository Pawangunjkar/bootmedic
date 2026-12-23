---
name: java-database-speed
description: Finds slow and repeated database calls in Java applications that use JPA, Hibernate or Spring Data, and proposes fixes. Use for N+1 queries, slow pages or endpoints, LazyInitializationException, missing indexes, slow batch inserts, or when someone shares a Hibernate SQL log, p6spy log or execution plan.
---

# Java database speed

Read the SQL log together with the entity classes, find the cause and propose a fix. The script reads files only and never connects to a database.

## Run it

Work from the project folder:

```
python "${CLAUDE_SKILL_DIR}/scripts/run.py" jpa_analyze --evidence <sql log file> --repo-path . + jpa_report --title "Database check"
```

- Use `python3` if `python` is missing. Python 3.10 or newer is needed, with no packages.
- For files outside the current folder, put `--root <folder>` before the first command.
- `--evidence -` reads a pasted log from standard input.
- `+` runs several commands in one go. `jpa_report` needs `jpa_analyze` in the same run.
- `--list` shows every command and `help <command>` shows its options.

## When there is no SQL log

1. `jpa_scan_entities --repo-path .` finds risky mappings without a log.
2. `jpa_check_indexes --repo-path .` finds foreign keys without an index in the entities or migrations.
3. To get a log, the user can set these for one test run, never in production:

```
logging.level.org.hibernate.SQL=debug
spring.jpa.properties.hibernate.generate_statistics=true
```

## Go deeper when it helps

| Question | Command |
|---|---|
| Which calls repeat for each row? | `jpa_find_n_plus_one --evidence <log> --repo-path .` |
| Which statements take the most time? | `jpa_slow_queries --evidence <log>` (the log must contain timings) |
| Did the fix work? | `jpa_compare_runs --before <log> --after <log>` |
| Is this execution plan bad? | `jpa_analyze_plan --plan <file> --dialect postgresql` |
| What does a finding mean? | `jpa_explain_rule --rule-id <id>` |

## Explain the result

- Start with the finding that costs the most queries or time. Give the class and line.
- Open the entity and repository before proposing a change. Show the fix as a small diff.
- Without timings, say that the result counts queries and does not measure speed.
- "Database evidence" lines are queries for the user to run. Never run them on production, and never use EXPLAIN ANALYZE on a statement that writes.
- Propose index changes as a migration file, and mention that each index makes writes slower.
- Logs can hold personal data. Do not repeat bind values that you do not need.
- Change project files only if the user asks.
