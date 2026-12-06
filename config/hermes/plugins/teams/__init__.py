"""`/teams` — one command for a five-role team with one model per role.

Manual by design: nothing runs until someone types `/teams run`. `run` returns
immediately and the pipeline continues in a background thread, because a run
takes minutes and a command must not freeze the TUI; `/teams log` follows it.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

try:  # package import when the host loads the plugin as a module
    from . import team as T
except ImportError:  # flat import when the plugin directory is on sys.path
    import team as T  # type: ignore[no-redef]

_CTX = None
_RUN_LOCK = threading.Lock()
_RUNNING: dict = {"active": False, "goal": "", "started": 0.0}

USAGE = """`/teams` — equipo de cinco roles, un modelo por rol.

  /teams init             crea o actualiza los cuatro perfiles de trabajo
  /teams status           modelo y toolset reales de cada rol
  /teams run <objetivo>   lanza el pipeline en el directorio actual
  /teams log              resumen del último run
  /teams roles            qué hace cada rol y con qué modelo

El leader eres tú (esta sesión): no tiene perfil propio."""


def _fmt_tokens(tokens: dict) -> str:
    if not tokens:
        return "—"
    return f"{int(tokens.get('input') or 0):,} in / {int(tokens.get('output') or 0):,} out"


def _handle_command(raw_args: str = "") -> str:
    parts = (raw_args or "").strip().split(None, 1)
    verb = parts[0].lower() if parts else ""
    rest = parts[1].strip() if len(parts) > 1 else ""

    if verb in ("", "help", "-h", "--help"):
        return USAGE
    if verb == "roles":
        return _roles()
    if verb == "status":
        return _status()
    if verb == "init":
        return _init(verify="verify" in rest.lower())
    if verb == "log":
        return _log()
    if verb == "run":
        return _run(rest)
    return f"`/teams {verb}` no existe.\n\n{USAGE}"


# --------------------------------------------------------------------------- #
# Verbs
# --------------------------------------------------------------------------- #


def _roles() -> str:
    lines = ["rol        modelo              qué hace", "-" * 74]
    for role, spec in T.ROLES.items():
        lines.append(f"{role:<10} {spec['model']:<19} {spec['description']}")
    lines.append(f"{T.LEADER:<10} {'(esta sesión)':<19} orquesta, aprueba el lote, responde")
    return "\n".join(lines)


def _status() -> str:
    rows = [T.profile_state(role) for role in T.ROLES]
    lines = ["rol        perfil  modelo              toolsets", "-" * 84]
    missing = 0
    for row in rows:
        flag = "ok" if row["exists"] else "FALTA"
        if not row["exists"]:
            missing += 1
        lines.append(f"{row['role']:<10} {flag:<7} {row['model']:<19} {row['toolsets']}")
    lines.append("")
    lines.append("Todo en orden." if not missing else f"{missing} perfil(es) sin crear: ejecuta /teams init")
    last = T.teams_root() / "last.json"
    if last.exists():
        try:
            data = json.loads(last.read_text())
            lines.append(f"Último run: {'OK' if data.get('ok') else 'con fallos'} · "
                         f"{data.get('steps', 0)} pasos · {_fmt_tokens(data.get('tokens', {}))} · "
                         f"{data.get('run_dir', '')}")
        except (ValueError, OSError):
            pass
    return "\n".join(lines)


def _init(verify: bool = False) -> str:
    results = [T.ensure_profile(role) for role in T.ROLES]
    lines = ["rol        resultado", "-" * 46]
    failed = 0
    for result in results:
        if result.get("ok"):
            note = ", ".join(result.get("notes") or []) or "actualizado"
            lines.append(f"{result['role']:<10} {note}")
        else:
            failed += 1
            lines.append(f"{result['role']:<10} ERROR: {result.get('error', '')}")
    if verify:
        lines += ["", "verificación real (una llamada mínima por rol):", "-" * 46]
        for role in T.ROLES:
            probe = T.probe_role(role)
            if probe["ok"]:
                lines.append(f"{role:<10} responde")
            else:
                failed += 1
                lines.append(f"{role:<10} FALLA: {probe.get('error', '')}")
        lines.append("")
        lines.append("La verificación gasta ~15K tokens de prompt por rol.")
    lines.append("")
    lines.append("Perfiles listos. Nada se ejecuta hasta /teams run." if not failed
                 else f"{failed} problema(s) detectados; resuélvelos antes de un run.")
    return "\n".join(lines)


def _log() -> str:
    last = T.teams_root() / "last.json"
    if not last.exists():
        return "Sin runs todavía. `/teams run <objetivo>` para lanzar el primero."
    try:
        data = json.loads(last.read_text())
    except (ValueError, OSError) as exc:
        return f"No pude leer el último resumen: {exc}"
    lines = [f"run: {data.get('run_dir', '')}",
             f"resultado: {'OK' if data.get('ok') else 'con fallos'} — {data.get('note', '')}",
             f"gasto: {_fmt_tokens(data.get('tokens', {}))} en {data.get('steps', 0)} pasos", "",
             "paso              ok    segundos  error"]
    for stage in data.get("stages", []):
        lines.append(f"{stage.get('stage', ''):<17} {str(stage.get('ok')):<5} "
                     f"{stage.get('duration_s', 0):<9} {stage.get('error', '')}")
    return "\n".join(lines)


def _run(goal: str) -> str:
    if not goal:
        return "Falta el objetivo.\n\nEjemplo: /teams run \"añade un endpoint /health con su test\""
    with _RUN_LOCK:
        if _run_active():
            return (f"Ya hay un run en marcha: «{_RUNNING.get('goal', '')}». "
                    "Espera a que acabe y mira /teams log.")
        _RUNNING.update(active=True, goal=goal, started=0.0)

    workdir = Path(os.getcwd())
    missing = [role for role in T.ROLES if not T.profile_dir(role).exists()]
    if missing:
        return (f"Faltan perfiles: {', '.join(missing)}.\nEjecuta `/teams init` primero "
                "(y revisa /teams status).")

    def worker() -> None:
        try:
            T.run_pipeline(goal, workdir, log=lambda _msg: None)
        finally:
            with _RUN_LOCK:
                _RUNNING.update(active=False, goal="")

    thread = threading.Thread(target=worker, name="teams-run", daemon=True)
    thread.start()
    return (f"Run lanzado en {workdir}\nobjetivo: {goal}\n\n"
            "Tarda minutos. Sigue con /teams log; no hace falta esperar aquí.")


def _run_active() -> bool:
    return bool(_RUNNING.get("active"))


# --------------------------------------------------------------------------- #
# Registration
# --------------------------------------------------------------------------- #


def register(ctx) -> None:  # noqa: D401 - plugin entry point
    global _CTX
    _CTX = ctx
    ctx.register_command(
        "teams",
        _handle_command,
        description="Run a five-role team (analyst, writer, executor, documenter)",
        args_hint="init | status | run <objetivo> | log | roles",
    )
