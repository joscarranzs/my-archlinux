# Plugin & Install Audit

For "check my install", "are there orphan/stale plugins", "something breaks after a wipe/update", and for any post-reinstall verification. Audit the *registry*, then the *references to it* — an orphan is almost never a missing plugin directory.

## Inventory (run these first, they are cheap and authoritative)

```bash
hermes plugins list --json        # name, status, version, source, removed — parse this, never the wrapped table
hermes plugins doctor <name>      # per plugin: manifest, import, registration vs. declarations
hermes plugins capabilities       # declared vs. granted capabilities
hermes plugins check-updates      # pinned catalog sha vs latest
hermes config check               # config version + missing/unknown keys
hermes doctor                     # overall health; plugin/tool warnings land here
```

`plugins list --json` is the whole registry including bundled plugins. Treat `source: bundled` as core surface, not user-installed plugins, and count only non-bundled rows when reporting to the user.

## Cross-check matrix

A plugin is consistent only when all of these agree:

| Where | What it proves |
|---|---|
| `config.yaml` → `plugins.enabled` / `plugins.disabled` | what the loader will start |
| `$HERMES_HOME/plugins/<name>/plugin.yaml` | what exists on disk (`name:` field, not the dir name) |
| `$HERMES_HOME/plugins/.install-metadata.json` | provenance: catalog repo, pinned sha, `revision` |
| `config.yaml` → `_default_plugins_installed` | what the installer last ensured |
| `$HERMES_HOME/plugin-data/<dir>` | runtime data — **not** proof a plugin of that name exists |

Any name in `enabled` with no directory is a hard fault (loader error). A directory with no `enabled` entry is installed-but-off, which is legitimate; report it, do not "fix" it.

**`plugin-data/<dir>` is not named after the plugin that owns it.** Replacement/merged plugins keep the legacy data dir on purpose so old installs keep pairing state. Read the plugin's README for the `plugin-data/...` path it documents before calling the directory orphaned.

## Orphan references live outside the registry

When a plugin is removed, the registry goes clean and the breakage comes from everywhere that still expects it. Check, in this order:

1. `$HERMES_HOME/hooks/` — executables left behind.
2. `hermes cron list` — jobs whose prompt/tool assumes the plugin.
3. `$HERMES_HOME/skills/**` and `SOUL.md` — skills that name the plugin's tools; `grep -rn "<plugin>\|<its tools>" skills/ SOUL.md`.
4. Local launchers and wrappers (`~/.local/bin/hermes`, any shim, tmux/desktop entries) — env vars exported for a plugin that no longer loads.
5. Local source patches in `$HERMES_HOME/hermes-agent` (`git status`, `git diff`) — a hand-patched client half whose server-side plugin is gone.

**Symptom → orphan map:** `Unrecognized slash command /X` in `$HERMES_HOME/logs/errors.log` means the client (TUI/desktop, often a local patch) sent `/X` and no plugin registered it. The turn is lost, not just decorated — that is the user-visible "Hermes is broken" that a clean plugin list will not explain.

## Pitfall: the session's own environment lies about the user's shell

Your `terminal` calls inherit PATH and env from the running gateway, not from the user's login shell. So `command -v hermes` shows the launcher on the gateway's PATH, and any `HERMES_*` var present in the gateway looks like it is set everywhere.

Always re-test with a clean env before concluding anything about the user's shell:

```bash
env -i HOME=$HOME TERM=xterm bash -lic 'echo "VAR=${VAR:-unset}"; command -v hermes; echo "$PATH"'
```

A var that is `unset` there is only stale in long-lived terminals started before the export was removed — tell the user to restart that terminal (or `unset` it), and do not "fix" configs that are already correct.

## Pitfall: do not restart the gateway to clear its env

The agent session runs *inside* the gateway process; killing it kills the audit. A gateway with `--idle-exit` drops its stale environment on its own once idle. Report the stale env, leave the process alone.

## Reading config.yaml when the bundled python has no yaml

`$HERMES_HOME/tools/python-*/bin/python3` does not ship PyYAML (it runs Hermes, not scripts). Use the bundled node + the repo's js-yaml instead:

```bash
~/.hermes/tools/node-*/bin/node -e "const y=require('/home/$USER/.hermes/hermes-agent/node_modules/js-yaml');const fs=require('fs');const d=y.load(fs.readFileSync(process.argv[1],'utf8'));console.log(Object.keys(d))" ~/.hermes/config.yaml
```

js-yaml v4 **throws on duplicate mapping keys**, so a clean load doubles as the duplicate-key check that matters most: a duplicated section in YAML is silently last-wins and produces exactly the "my setting does nothing" report.

## Do not mistake size or layout for corruption

A default `config.yaml` is comment-heavy (thousands of lines, six figures of bytes) because every option ships documented; and section header comments sometimes land inside a neighbouring block after migrations. Neither is a defect on its own. Prove corruption with `hermes config check`, a YAML load, or a value read back via `hermes config get KEY` — never by eyeballing length or ordering.

## Reporting

Lead with the verdict, not the hunt: "plugins are clean, one leftover wiring" in the first line, then the evidence. This audit is read-only and cheap, so finish it in one pass and answer once — the user reading a silent stream of probes will interrupt with "is it done yet?", which is a signal the report was late, not that the work was wrong. Reply in the language the user used.

Give a table of the installed (non-bundled) plugins with status + provenance, then a short verdict: what is consistent, what is orphaned, and the one or two things the user must decide (restore from the pre-wipe backup vs. remove the wiring). Close with a single question when a real fork exists (restore vs. remove) rather than applying either unasked.

Backups written by a wipe script hold `plugins.tar.gz`, `skills.tar.gz`, `vendor-patches.diff`; a plugin that is gone locally can be read straight out of the tarball (`tar -xzf plugins.tar.gz -C /tmp plugins/<name>`) to check compatibility (`requires_hermes`, `register_*` calls) before offering to restore it.
