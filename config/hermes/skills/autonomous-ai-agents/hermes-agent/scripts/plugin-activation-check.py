#!/usr/bin/env python3
"""Print what the RUNNING plugin loader actually registered for a plugin, and whether that
command reaches the client's slash palette.

`hermes plugins validate` registers a plugin in isolation, so it cannot see the built-in
slash-command table: a command name that a built-in already owns passes validation and is
then skipped by the loader with one stderr line. This asks the real manager instead, and then
checks the catalog the TUI reads (`commands.catalog`) — a long-lived gateway that booted before
the command existed keeps serving the old list even though this process registers fine.

Usage:
    python plugin-activation-check.py <plugin-key> [command ...]

Exit codes: 0 = plugin loaded and every listed command registered and listed in the catalog,
1 = loaded but a command is missing or absent from the catalog, 2 = the plugin is not in the
manager's activation summary at all.
"""

from __future__ import annotations

import sys

RELOAD_HINT = (
    '  python -c "from gateway.control_socket import reload_gateway_plugins; '
    'from hermes_constants import get_hermes_home; from pathlib import Path; '
    'print(reload_gateway_plugins(Path(get_hermes_home())))"'
)


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip())
        return 2
    key, wanted = argv[0], argv[1:]

    from hermes_cli.plugins import get_plugin_manager
    from hermes_cli.plugins_activation import activation_summaries

    manager = get_plugin_manager()
    manager.discover_and_load(force=True)
    summaries = {s.get("key"): s for s in activation_summaries(manager)}
    summary = summaries.get(key)
    if summary is None:
        print(f"plugin {key!r} is not loaded (nothing in the activation summary)")
        print("loaded keys:", ", ".join(sorted(k for k in summaries if k)) or "<none>")
        return 2

    now = summary.get("activated_now") or {}
    commands = list(now.get("gateway_commands") or [])
    print(f"plugin:   {key}")
    print(f"commands: {commands or '<none>'}")
    print(f"hooks:    {list(now.get('hooks') or []) or '<none>'}")
    print(f"deferred: {summary.get('deferred') or '<none>'}")
    error = summary.get("load_error") or now.get("load_error")
    if error:
        print(f"load_error: {error}")

    missing = [c for c in wanted if c not in commands]
    if missing:
        print(f"MISSING commands: {missing} — a built-in probably owns the name; check")
        print("  grep -o 'CommandDef(\"[a-z0-9_-]*\"' hermes_cli/commands.py")
        return 1

    if not commands:
        return 0

    # The loader keeping a name is not the same as the client offering it: the palette is built
    # from the gateway's catalog, so a gateway that booted before the command existed serves the
    # previous plugin version until its plugins are reloaded.
    try:
        from tui_gateway.command_discovery import command_catalog

        pairs = [entry[0] for entry in (command_catalog().get("pairs") or []) if entry]
    except Exception as exc:  # catalog discovery is a degrade boundary, never a hard failure
        print(f"catalog:  <unavailable: {exc}>")
        return 0

    stale = [c for c in commands if f"/{c}" not in pairs]
    print(f"catalog:  {[c for c in commands if f'/{c}' in pairs] or '<none>'} of {len(pairs)} entries")
    if stale:
        print(f"STALE: {stale} registered here but absent from the catalog the client reads")
        print("  reload the running gateway's plugins, then reopen the TUI (its palette is refetched on connect):")
        print(RELOAD_HINT)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
