# BootMedic

BootMedic helps Claude check Java and Spring Boot applications. It answers three questions:

| Skill | Question | You give it |
|---|---|---|
| `java-upgrade-check` | What blocks our upgrade, and how much work is it? | A Maven or Gradle project, or only its build file |
| `java-database-speed` | Which database calls are slow or repeated? | A Hibernate SQL log, the entity classes, or both |
| `java-incident` | What caused this crash or hang? | A stack trace, log, thread dump, GC log or `hs_err` file |

## Try it

- "What blocks moving this project to Spring Boot 4?"
- "This page runs hundreds of queries. Here is the SQL log. Find the cause."
- "Here is a stack trace from production. What happened, and which commit is near it?"

## What it covers

- **Upgrades:** Java 8 to 21, Spring Boot 2 to 3 and 3 to 4, and `javax` to `jakarta`. It checks code, build files, properties, libraries and JVM options, and gives the file and line for each finding.
- **Database:** N+1 queries, repeated queries, paging in memory, missing batching, eager loading, missing indexes and execution plans, for Hibernate 5 and 6.
- **Incidents:** version clashes, null pointers, memory, deadlocks, stuck threads, connection pools, database errors and JVM crashes.

It also says what it could not check, so a clean result with gaps does not look like a clean project.

## What it does on your computer

- It runs Python scripts that are included in this plugin as readable source. They use only the Python standard library. Nothing is downloaded or installed.
- It reads files in the current folder, and in other folders only when you name them. Upgrade checks also read jar files in your local Maven folder (`~/.m2`).
- It does not change your project, build it, or connect to a database.
- The scripts make no network calls and collect no usage data. Claude sees the script output, as it does with any command it runs.
- It starts only these programs, if they are installed: `git` (read-only commands), `java` (to test JVM options, except those that name a file or command) and `jdeps`.
- It writes a cache, and reports that you ask it to save, in `.bootmedic` in your home folder. You can delete that folder at any time.
- It masks passwords, tokens and similar values that it recognises. Check a report before you share it.

## Install in Claude Code

```
/plugin install bootmedic --marketplace Pawangunjkar/bootmedic
```

## Requirements

Python 3.10 or newer. Git and a JDK are optional.

## Limits

- It reads code without running it, so it cannot see problems that only appear at run time. Test every upgrade against the old version.
- Gradle builds with custom plugins, and versions set by a BOM, are only partly visible.
- Effort figures are planning estimates. They assume that people make the changes by hand.

## Help

Report a problem at https://github.com/Pawangunjkar/bootmedic/issues. Please remove private data from logs first.

BootMedic is free and open source under the MIT licence. It is made by Pawan Gunjkar, who also does [Spring Boot upgrades](https://payhip.com/pgdevtools/spring-boot-upgrades) as a paid service.

Java is a trademark of Oracle. Spring and Spring Boot are trademarks of Broadcom. This project is not connected to either company.
