"""BootMedic command line for the java-incident skill. Run with --list to see the commands."""

import sys

sys.dont_write_bytecode = True

if sys.version_info < (3, 10):
    raise SystemExit("BootMedic needs Python 3.10 or newer. This is " + sys.version.split()[0])

import cli_runtime


def build():
    from incident_triage.context import TriageContext
    from incident_triage.incident_tools import register_incident_tools
    from incident_triage.parse_tools import register_parse_tools
    from incident_triage.classify_tools import register_classify_tools
    from incident_triage.code_tools import register_code_tools
    from incident_triage.classpath_tools import register_classpath_tools

    registry = cli_runtime.Registry()
    ctx = TriageContext.from_env()
    register_incident_tools(registry, ctx)
    register_parse_tools(registry, ctx)
    register_classify_tools(registry, ctx)
    register_code_tools(registry, ctx)
    register_classpath_tools(registry, ctx)
    COMMANDS.update(registry.tools)
    return registry


from incident_triage.hints import COMMANDS

if __name__ == "__main__":
    raise SystemExit(cli_runtime.main("TRIAGE", build))
