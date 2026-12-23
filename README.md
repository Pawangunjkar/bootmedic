# BootMedic

A free Claude plugin that checks Java and Spring Boot applications: what blocks an upgrade, which database calls are slow, and what caused a crash.

**[Read what it does and what it touches](plugin/README.md)**

## Install in Claude Code

```
/plugin install bootmedic --marketplace Pawangunjkar/bootmedic
```

Then ask: "What blocks moving this project to Spring Boot 4?"

You need Python 3.10 or newer. Nothing else is installed.

## Work on it

The scripts in `plugin/skills/*/scripts` are generated from three open-source MCP servers. Change the tools there, then rebuild:

- [java-upgrade-planner-mcp](https://github.com/Pawangunjkar/java-upgrade-planner-mcp)
- [jpa-sql-analyzer-mcp](https://github.com/Pawangunjkar/jpa-sql-analyzer-mcp)
- [java-incident-triage-mcp](https://github.com/Pawangunjkar/java-incident-triage-mcp)

```
python tools/build_plugin.py ..
python -m unittest discover -s tests
```

The MCP servers can do more, such as trying automated changes on a copy of a project. The plugin leaves out everything that runs Maven.

MIT licence.
