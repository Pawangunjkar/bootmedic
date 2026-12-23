"""BootMedic command line for the java-upgrade-check skill. Run with --list to see the commands."""

import sys

sys.dont_write_bytecode = True

if sys.version_info < (3, 10):
    raise SystemExit("BootMedic needs Python 3.10 or newer. This is " + sys.version.split()[0])

import cli_runtime


def build():
    from upgrade_planner.context import UpgradeContext
    from upgrade_planner.scan_tools import register_scan_tools
    from upgrade_planner.plan_tools import register_plan_tools
    from upgrade_planner.report_tools import register_report_tools

    registry = cli_runtime.Registry()
    ctx = UpgradeContext.from_env()
    register_scan_tools(registry, ctx)
    register_plan_tools(registry, ctx)
    register_report_tools(registry, ctx)
    COMMANDS.update(registry.tools)
    return registry


from upgrade_planner.hints import COMMANDS

if __name__ == "__main__":
    raise SystemExit(cli_runtime.main("UPGRADE", build))
