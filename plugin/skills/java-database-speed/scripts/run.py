"""BootMedic command line for the java-database-speed skill. Run with --list to see the commands."""

import sys

sys.dont_write_bytecode = True

if sys.version_info < (3, 10):
    raise SystemExit("BootMedic needs Python 3.10 or newer. This is " + sys.version.split()[0])

import cli_runtime


def build():
    from sql_analyzer.context import JpaContext
    from sql_analyzer.analyze_tools import register_analyze_tools
    from sql_analyzer.log_tools import register_log_tools
    from sql_analyzer.mapping_tools import register_mapping_tools
    from sql_analyzer.db_tools import register_db_tools
    from sql_analyzer.fix_tools import register_fix_tools

    registry = cli_runtime.Registry()
    ctx = JpaContext.from_env()
    register_analyze_tools(registry, ctx)
    register_log_tools(registry, ctx)
    register_mapping_tools(registry, ctx)
    register_db_tools(registry, ctx)
    register_fix_tools(registry, ctx)
    COMMANDS.update(registry.tools)
    return registry


from sql_analyzer.hints import COMMANDS

if __name__ == "__main__":
    raise SystemExit(cli_runtime.main("JPA", build))
