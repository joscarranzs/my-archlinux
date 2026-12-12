#!/usr/bin/env python3
"""Render the palette onto every colour surface that outlives the UI.

One source (theme/palette.json, two modes, light by default) becomes the files
the rest of the desktop reads: the terminal scheme, the GTK named colours, the
herdr themes and the Hyprland window borders. Geometry, fonts and behaviour are
not touched — only colour.

    apply.py                 render the default mode into the repo
    apply.py --mode dark     render the other mode (hypr/gtk/kitty follow it)
    apply.py --check         exit 1 if a rendered file drifted from the palette
    apply.py --deploy        copy the rendered files to ~/.config (live preview)

Nothing here guesses a value: every colour comes from the palette, and the
contrast invariants are asserted before anything is written, so a palette edit
that breaks legibility fails loudly instead of shipping.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "theme"
PALETTE = THEME / "palette.json"
LOOK = THEME / "look.json"
MOTION = THEME / "motion.json"
SCALE = THEME / "scale.json"
TYPO = THEME / "typography.json"
TEMPLATES = THEME / "templates"


def lum(hexrgb: str) -> float:
    h = hexrgb.lstrip("#")[:6]
    ch = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    ch = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def contrast(a: str, b: str) -> float:
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def mix(a: str, b: str, t: float) -> str:
    ca = [int(a.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ca, cb))


def qt_hex(value: str) -> str:
    """CSS RRGGBBAA is not Qt's AARRGGBB: a scrim handed over verbatim renders
    with the alpha in the red channel and paints an opaque colour."""
    h = value.lstrip("#")
    if len(h) == 8:
        h = h[6:] + h[:6]
    return "#" + h.upper()


def invariants(p: dict[str, str], mode: str) -> list[str]:
    """Colours that must stay readable. Decorative steps are exempt and listed."""
    base = p["surface/base"]
    text = ["text/ink", "text/inkBright", "text/inkSoft", "text/inkMuted"]
    ansi = [f"ansi/{n}" for n in ("red", "green", "yellow", "blue", "magenta", "cyan", "white")]
    ansi += [f"ansi/bright{n}" for n in ("Red", "Green", "Yellow", "Blue", "Magenta", "Cyan", "White")]
    # A wash is a 14 % tint of its signal on the base: it is never text, so the
    # 4.5 floor does not apply to it (the label over a wash is text/ink).
    signal = [k for k in p if k.startswith("signal/") and not k.endswith("Wash")]
    bad = []
    for k in text + ansi + signal:
        r = contrast(p[k][:7], base)
        if r < 4.5:
            bad.append(f"{mode}: {k} {p[k]} is {r:.2f}:1 on surface/base, needs 4.50")
    for k in ("border/focus", "border/window", "surface/borderStrong"):
        if contrast(p[k][:7], base) < 3.0:
            bad.append(f"{mode}: {k} is {contrast(p[k][:7], base):.2f}:1, needs 3.00 as a boundary")
    for s in signal:
        r = contrast(p["onAccent/signal"], p[s])
        if r < 4.5:
            bad.append(f"{mode}: onAccent/signal on {s} is {r:.2f}:1, needs 4.50")
    return bad


def kitty(p: dict[str, str]) -> str:
    slots = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
    lines = [
        "# Generated from theme/palette.json by scripts/theme/apply.py - do not edit.",
        "# Background, foreground and the 16 ANSI slots come from the palette; the",
        "# 232-255 grays are an interpolation of the same two ends so a TUI that asks",
        "# for a 256-colour gray lands inside the palette instead of on xterm's.",
        f"foreground {p['text/ink']}",
        f"background {p['surface/base']}",
        f"selection_foreground {p['text/ink']}",
        f"selection_background {p['surface/selection']}",
        f"cursor {p['accent/primary']}",
        f"cursor_text_color {p['onAccent/primary']}",
        f"url_color {p['reading/cyan']}",
        "",
    ]
    for i, name in enumerate(slots):
        lines.append(f"color{i} {p['ansi/' + name]}")
    for i, name in enumerate(slots):
        lines.append(f"color{i + 8} {p['ansi/bright' + name[0].upper() + name[1:]]}")
    lines.append("")
    for i in range(232, 256):
        t = (i - 232) / 23
        lines.append(f"color{i} {mix(p['surface/base'], p['text/ink'], t)}")
    return "\n".join(lines) + "\n"


GTK3_KEYS = {
    "theme_fg_color": "text/ink",
    "theme_text_color": "text/ink",
    "theme_bg_color": "surface/base",
    "theme_base_color": "surface/raised",
    "theme_selected_bg_color": "accent/primary",
    "theme_selected_fg_color": "onAccent/primary",
    "theme_unfocused_fg_color": "text/inkMuted",
    "theme_unfocused_text_color": "text/ink",
    "theme_unfocused_bg_color": "surface/base",
    "theme_unfocused_base_color": "surface/raised",
    "theme_unfocused_selected_bg_color": "accent/secondary",
    "theme_unfocused_selected_fg_color": "onAccent/primary",
    "insensitive_fg_color": "text/disabled",
    "insensitive_bg_color": "surface/raised",
    "insensitive_base_color": "surface/raised",
    "borders": "surface/border",
    "unfocused_borders": "surface/line",
    "content_view_bg": "surface/raised",
    "text_view_bg": "surface/raised",
    "warning_color": "signal/yellow",
    "error_color": "signal/red",
    "success_color": "signal/green",
    "warning_fg_color": "onAccent/signal",
    "warning_bg_color": "signal/yellow",
    "error_fg_color": "onAccent/signal",
    "error_bg_color": "signal/red",
}

GTK4_KEYS = {
    "accent_color": "accent/primary",
    "accent_bg_color": "accent/primary",
    "accent_fg_color": "onAccent/primary",
    "window_bg_color": "surface/base",
    "window_fg_color": "text/ink",
    "view_bg_color": "surface/raised",
    "view_fg_color": "text/ink",
    "headerbar_bg_color": "surface/raised",
    "headerbar_fg_color": "text/ink",
    "headerbar_border_color": "surface/border",
    "headerbar_backdrop_color": "surface/base",
    "headerbar_shade_color": "surface/line",
    "sidebar_bg_color": "surface/base",
    "sidebar_fg_color": "text/ink",
    "sidebar_backdrop_color": "surface/base",
    "sidebar_shade_color": "surface/line",
    "secondary_sidebar_bg_color": "surface/base",
    "secondary_sidebar_fg_color": "text/ink",
    "secondary_sidebar_backdrop_color": "surface/base",
    "secondary_sidebar_shade_color": "surface/line",
    "card_bg_color": "surface/raisedHigh",
    "card_fg_color": "text/ink",
    "card_shade_color": "surface/line",
    "dialog_bg_color": "surface/raised",
    "dialog_fg_color": "text/ink",
    "popover_bg_color": "surface/raised",
    "popover_fg_color": "text/ink",
    "thumbnail_bg_color": "surface/raisedHigh",
    "thumbnail_fg_color": "text/ink",
    "success_color": "signal/green",
    "warning_color": "signal/yellow",
    "error_color": "signal/red",
    "destructive_color": "signal/red",
    "success_bg_color": "signal/green",
    "success_fg_color": "onAccent/signal",
    "warning_bg_color": "signal/yellow",
    "warning_fg_color": "onAccent/signal",
    "error_bg_color": "signal/red",
    "error_fg_color": "onAccent/signal",
    "destructive_bg_color": "signal/red",
    "destructive_fg_color": "onAccent/signal",
}


def gtk3(p: dict[str, str]) -> str:
    head = """/* Generated from theme/palette.json by scripts/theme/apply.py - do not edit.
 *
 * Adwaita reads its colours from these named colours, so redefining them puts a
 * GTK3 app on this palette without replacing the theme: geometry, widget
 * behaviour and every other style stay Adwaita's, only the ink changes.
 *
 * Only colours are defined here. Geometry belongs to the theme, and a rule that
 * re-draws a widget's internals is what breaks a GTK app on the next release.
 */
"""
    body = "".join(f"@define-color {k} {p[v]};\n" for k, v in GTK3_KEYS.items())
    tail = """
window, dialog, .background {
  background-color: @theme_bg_color;
  color: @theme_fg_color;
}

headerbar, .titlebar {
  background-color: @theme_base_color;
  color: @theme_fg_color;
  border-color: @borders;
}

.view, treeview.view, textview text, popover, menu {
  background-color: @theme_base_color;
  color: @theme_fg_color;
}

.view:selected, treeview.view:selected, row:selected, list row:selected {
  background-color: @theme_selected_bg_color;
  color: @theme_selected_fg_color;
}
"""
    return head + body + tail


def gtk4(p: dict[str, str]) -> str:
    head = """/* Generated from theme/palette.json by scripts/theme/apply.py - do not edit.
 *
 * libadwaita and GTK4 read their colours from these named colours, so
 * redefining them puts a GTK4 app on this palette while every widget keeps
 * Adwaita's geometry and behaviour.
 *
 * Only colours are defined here: a rule re-drawing a widget's internals is what
 * breaks a GTK app on the next release.
 */
"""
    return head + "".join(f"@define-color {k} {p[v]};\n" for k, v in GTK4_KEYS.items())


def hypr(p: dict[str, str], mode: str) -> str:
    # background_color is what the compositor paints before anything else draws;
    # with no wallpaper renderer on this branch it is the desktop itself.
    return (
        f"-- Generated from theme/palette.json by scripts/theme/apply.py ({mode}) - do not edit.\n"
        "hl.config({\n"
        "    general = {\n"
        f"        [\"col.active_border\"] = \"{p.get('border/window', p['accent/primary'])}\",\n"
        f"        [\"col.inactive_border\"] = \"{p['surface/border']}\",\n"
        "    },\n"
        f"    misc = {{ background_color = \"{p['surface/base']}\" }},\n"
        "})\n"
    )


def herdr(p: dict[str, str], mode: str) -> str:
    slots = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
    theme = {
        "background": p["surface/base"],
        "foreground": p["text/ink"],
        "selection": p["surface/selection"],
        "cursor": p["accent/primary"],
        "ansi": [p["ansi/" + s] for s in slots]
        + [p["ansi/bright" + s[0].upper() + s[1:]] for s in slots],
        "colors": {
            "background": p["surface/base"],
            "foreground": p["text/ink"],
            "surface": p["surface/raised"],
            "popover": p["surface/raisedHigh"],
            "raised": p["surface/raised"],
            "hover": p["surface/selection"],
            "border": p["surface/border"],
            "input": p["surface/base"],
            "muted": p["text/inkMuted"],
            "dim": p["text/inkFaint"],
            "accent": p["accent/primary"],
            "accent_foreground": p["onAccent/primary"],
            "ring": p["border/focus"],
            "working": p["signal/yellow"],
            "blocked": p["signal/red"],
            "done": p["signal/green"],
            "idle": p["surface/line"],
            "unknown": p["surface/line"],
        },
    }
    return json.dumps(theme, indent=2) + "\n"


def lua_val(value) -> str:
    """Python literals are not Lua literals: True/False/None must be spelled."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return f"{value}"


def look_lua(look: dict, scale: dict) -> str:
    general = look["general"]
    deco = look["decoration"]
    gaps_out = general["gaps_out"]
    if isinstance(gaps_out, dict):
        out = "\n".join(f"            {k} = {v}," for k, v in gaps_out.items())
        gaps = "        gaps_out = {\n" + out + "\n        },"
    else:
        gaps = f"        gaps_out = {gaps_out},"
    lines = [
        "-- Generated from theme/look.json by scripts/theme/apply.py - do not edit.",
        "hl.config({",
        "    general = {",
        f"        gaps_in = {general['gaps_in']},",
        gaps,
        f"        border_size = {scale['stroke']['border']},",
        "    },",
        "    decoration = {",
    ]
    for key in ("rounding", "active_opacity", "inactive_opacity", "fullscreen_opacity",
                "dim_inactive", "dim_strength"):
        if key in deco:
            lines.append(f"        {key} = {lua_val(deco[key])},")
    for key in ("blur", "shadow"):
        if key in deco:
            lines.append(f"        {key} = {{ enabled = {str(deco[key]).lower()} }},")
    lines += ["    },", "})", ""]
    return "\n".join(lines)


def motion_lua(motion: dict) -> str:
    lines = [
        "-- Generated from theme/motion.json by scripts/theme/apply.py - do not edit.",
        f"hl.config({{ animations = {{ enabled = {str(motion['enabled']).lower()} }} }})",
    ]
    for name, points in motion["curves"].items():
        pts = ", ".join("{%s, %s}" % (a, b) for a, b in points)
        lines.append(f'hl.curve("{name}", {{ type = "bezier", points = {{ {pts} }} }})')
    for leaf in motion["leaves"]:
        # Hyprland's animation speed is deciseconds; the source is milliseconds.
        speed = f"{leaf['ms'] / 100:g}"
        parts = [f'leaf = "{leaf["leaf"]}"', "enabled = true", f"speed = {speed}",
                 f'bezier = "{leaf["curve"]}"']
        if "style" in leaf:
            parts.append(f'style = "{leaf["style"]}"')
        lines.append("hl.animation({ " + ", ".join(parts) + " })")
    lines.append("")
    return "\n".join(lines)


# Hermes clothes its chrome in the palette: one role block, both modes.
HERMES_ROLES = {
    "background": "surface/base",
    "ui_accent": "accent/primary",
    "banner_accent": "accent/primary",
    "banner_title": "text/inkBright",
    "banner_text": "text/ink",
    "ui_label": "text/inkSoft",
    "banner_dim": "text/inkMuted",
    "banner_border": "surface/border",
    "ui_ok": "signal/green",
    "ui_warn": "signal/yellow",
    "ui_error": "signal/red",
    "prompt": "text/ink",
    "input_rule": "accent/primary",
    "response_border": "accent/primary",
    "status_bar_bg": "surface/raised",
    "status_bar_text": "text/inkSoft",
    "status_bar_strong": "text/inkBright",
    "status_bar_dim": "text/inkMuted",
    "status_bar_good": "signal/green",
    "status_bar_warn": "signal/yellow",
    "status_bar_bad": "signal/orange",
    "status_bar_critical": "signal/red",
    "session_label": "reading/cyan",
    "session_border": "surface/border",
    "completion_menu_bg": "surface/raised",
    "completion_menu_current_bg": "surface/selection",
    "completion_menu_meta_bg": "surface/raisedHigh",
    "completion_menu_meta_current_bg": "surface/selection",
    "selection_bg": "surface/selection",
    "shell_dollar": "ansi/blue",
    "voice_status_bg": "surface/raised",
}


def hermes_skin(p: dict[str, str], mode: str, name: str, slug: str) -> str:
    lines = [
        f"# Generated from theme/palette.json by scripts/theme/apply.py ({mode}) - do not edit.",
        f"name: {slug}-{mode}",
        f'description: "{name} · {mode} — the desktop palette, not a copy of it"',
        "",
        "colors:",
    ]
    lines += [f'  {role}: "{p[token]}"' for role, token in HERMES_ROLES.items()]
    lines += [
        "",
        "branding:",
        "  agent_name: Hermes Agent",
        '  prompt_symbol: "❯"',
        '  help_header: "(^_^)? Commands"',
        "",
        'tool_prefix: "┊"',
        "",
    ]
    return "\n".join(lines)


def yazi_theme(p: dict[str, str]) -> str:
    def c(token: str) -> str:
        return f'"{p[token]}"'

    return f"""# Generated from theme/palette.json by scripts/theme/apply.py - do not edit.

[manager]
cwd = {{ fg = {c('accent/primary')} }}
hovered = {{ fg = {c('onAccent/primary')}, bg = {c('accent/primary')} }}
preview_hovered = {{ underline = true }}
find_keyword = {{ fg = {c('signal/yellow')}, italic = true }}
find_position = {{ fg = {c('ansi/blue')}, bg = "reset", italic = true }}
marker_copied = {{ fg = {c('signal/green')}, bg = {c('signal/green')} }}
marker_cut = {{ fg = {c('signal/red')}, bg = {c('signal/red')} }}
marker_marked = {{ fg = {c('signal/yellow')}, bg = {c('signal/yellow')} }}
marker_selected = {{ fg = {c('accent/primary')}, bg = {c('accent/primary')} }}
tab_active = {{ fg = {c('onAccent/primary')}, bg = {c('accent/primary')} }}
tab_inactive = {{ fg = {c('text/ink')}, bg = {c('surface/raised')} }}
border_style = {{ fg = {c('surface/border')} }}

[status]
separator_open = ""
separator_close = ""
mode_normal = {{ fg = {c('onAccent/primary')}, bg = {c('accent/primary')}, bold = true }}
mode_select = {{ fg = {c('onAccent/signal')}, bg = {c('signal/green')}, bold = true }}
mode_unset = {{ fg = {c('onAccent/signal')}, bg = {c('signal/red')}, bold = true }}
progress_label = {{ fg = {c('text/ink')}, bold = true }}
progress_normal = {{ fg = {c('accent/primary')}, bg = {c('surface/raised')} }}
progress_error = {{ fg = {c('signal/red')}, bg = {c('surface/raised')} }}
perm_type = {{ fg = {c('accent/primary')} }}
perm_read = {{ fg = {c('signal/green')} }}
perm_write = {{ fg = {c('signal/yellow')} }}
perm_exec = {{ fg = {c('signal/red')} }}
perm_sep = {{ fg = {c('surface/border')} }}

[input]
border = {{ fg = {c('accent/primary')} }}
title = {{ fg = {c('accent/primary')} }}
value = {{ fg = {c('text/ink')} }}
selected = {{ reversed = true }}

[select]
border = {{ fg = {c('accent/primary')} }}
active = {{ fg = {c('ansi/blue')} }}
inactive = {{ fg = {c('text/ink')} }}

[which]
mask = {{ bg = {c('surface/raised')} }}
cand = {{ fg = {c('accent/primary')} }}
rest = {{ fg = {c('surface/border')} }}
desc = {{ fg = {c('text/ink')} }}
separator = "  "
separator_style = {{ fg = {c('surface/border')} }}

[help]
on = {{ fg = {c('ansi/blue')} }}
run = {{ fg = {c('accent/primary')} }}
desc = {{ fg = {c('text/ink')} }}
hovered = {{ bg = {c('surface/raised')}, bold = true }}
footer = {{ fg = {c('surface/base')}, bg = {c('text/ink')} }}

[filetype]
rules = [
  {{ url = "*/", fg = {c('accent/primary')} }},
  {{ mime = "image/*", fg = {c('signal/yellow')} }},
  {{ mime = "video/*", fg = {c('ansi/blue')} }},
  {{ mime = "audio/*", fg = {c('signal/green')} }},
  {{ mime = "application/zip", fg = {c('signal/red')} }},
  {{ mime = "application/gzip", fg = {c('signal/red')} }},
  {{ mime = "application/x-tar", fg = {c('signal/red')} }},
  {{ mime = "application/x-bzip", fg = {c('signal/red')} }},
  {{ mime = "application/x-7z-compressed", fg = {c('signal/red')} }},
  {{ mime = "application/x-rar", fg = {c('signal/red')} }},
  {{ mime = "application/pdf", fg = {c('signal/orange')} }},
  {{ url = "*", fg = {c('text/ink')} }},
  {{ url = ".*", fg = {c('surface/border')} }},
]
"""


def render(mode: str) -> dict[str, str]:
    palette = json.loads(PALETTE.read_text())
    modes = palette["modes"]
    p = modes[mode]
    name = palette["name"]
    slug = palette["slug"]
    wallpapers = {f"wallpapers/{slug}-{m}.svg": wallpaper_svg(modes[m], name, m) for m in modes}
    wallpapers["wallpapers/active.svg"] = wallpaper_svg(p, name, mode)
    # Every Quickshell surface gets the token object next to its shell.qml: a type in
    # the same directory is always resolvable, and the content is generated, so the
    # copies cannot drift. A surface added later is picked up on the next render.
    scale = json.loads(SCALE.read_text())
    motion = json.loads(MOTION.read_text())
    surfaces = sorted(d.parent.name for d in (REPO / "config/quickshell").glob("*/shell.qml"))
    typo = json.loads(TYPO.read_text())
    tokens = {f"config/quickshell/{s}/Appearance.qml": appearance_qml(
                  p, scale, motion, typo, name, mode)
              for s in surfaces}
    # The greeter is a theme directory, not a Quickshell config, but it reads the
    # same tokens: the file is generated into the theme and copied with it.
    tokens[f"config/sddm/themes/{slug}/GreeterAppearance.qml"] = appearance_qml(
        p, scale, motion, typo, name, mode, singleton=False)
    return {
        **tokens,
        "config/starship.toml": starship(p, name, mode),
        "config/quickshell/assets/arch.svg": arch_mark(p),
        **wallpapers,
        f"config/hermes/skins/{slug}-light.yaml": hermes_skin(modes["light"], "light", name, slug),
        f"config/hermes/skins/{slug}-dark.yaml": hermes_skin(modes["dark"], "dark", name, slug),
        "config/yazi/theme.toml": yazi_theme(p),
        "config/hypr/look.lua": look_lua(json.loads(LOOK.read_text()), json.loads(SCALE.read_text())),
        "config/hypr/animations.lua": motion_lua(json.loads(MOTION.read_text())),
        "config/kitty/theme.conf": kitty(p),
        "config/gtk-3.0/gtk.css": gtk3(p),
        "config/gtk-4.0/gtk.css": gtk4(p),
        "config/hypr/theme.lua": hypr(p, mode),
        f"config/herdr-app/themes/{slug}-light.json": herdr(modes["light"], "light"),
        f"config/herdr-app/themes/{slug}-dark.json": herdr(modes["dark"], "dark"),
    }


APPEARANCE_COLOURS = {
    "surface": "surface/base",
    "surfaceRaised": "surface/raised",
    "surfaceRaisedHigh": "surface/raisedHigh",
    "surfaceHover": "surface/hover",
    "surfacePressed": "surface/pressed",
    "surfaceLine": "surface/line",
    "surfaceBorder": "surface/border",
    "surfaceSelection": "surface/selection",
    "textInk": "text/ink",
    "textBright": "text/inkBright",
    "textSoft": "text/inkSoft",
    "textMuted": "text/inkMuted",
    "textFaint": "text/inkFaint",
    "accent": "accent/primary",
    "accentInk": "accent/primaryInk",
    # A QML property cannot be named onSomething: Qt reads it as a signal handler.
    "inkOnAccent": "onAccent/primary",
    "danger": "signal/red",
    "warning": "signal/yellow",
    "success": "signal/green",
    "info": "reading/cyan",
    "focus": "border/focus",
}


def appearance_qml(p: dict[str, str], scale: dict, motion: dict, typo: dict,
                   name: str, mode: str, singleton: bool = True) -> str:
    """One token object per surface: no panel and no greeter writes its own value."""
    lines = [
        f"// Generated from theme/palette.json, scale.json, motion.json and typography.json",
        f"// by scripts/theme/apply.py ({name} · {mode}) - do not edit.",
        "// The one place a surface reads a colour, a stroke, a radius, a spacing step or a",
        "// type size from. A surface that writes its own literal is drift.",
    ]
    if singleton:
        lines += ["// Same directory as shell.qml: read Appearance.<role>.", "pragma Singleton", ""]
    else:
        # SDDM loads the theme's Main.qml without a qmldir, so the greeter gets a
        # plain QtObject it instantiates instead of a singleton it cannot see.
        lines += ["// SDDM instantiates it: GreeterAppearance { id: appearance }.", ""]
    lines += [
        "import QtQuick",
        "",
        "QtObject {",
        f'    // The palette\'s own name: a wordmark that is typed by hand drifts the',
        f'    // moment the theme is renamed.',
        f'    readonly property string name: "{name}"',
        "",
        "    // Colour roles",
    ]
    for prop, token in APPEARANCE_COLOURS.items():
        lines.append(f'    readonly property color {prop}: "{qt_hex(p[token])}"')
    lines += ["", "    // Stroke"]
    lines.append(f"    readonly property int hairline: {scale['stroke']['hairline']}")
    lines.append(f"    readonly property int border: {scale['stroke']['border']}")
    lines += ["", "    // Radius"]
    for k, v in scale["radius"].items():
        lines.append(f"    readonly property int radius{k.capitalize()}: {v}")
    lines += ["", "    // Spacing"]
    for k, v in scale["space"].items():
        lines.append(f"    readonly property int space{k.capitalize()}: {v}")
    # Each surface's own grid: heights, icon sizes and pitches live here, so the
    # surface is positions only. A block added to scale.json is picked up on the
    # next render; a surface without one keeps the shared steps above.
    for surface, label in (("lock", "Lock screen metrics"), ("bar", "Bar metrics"),
                           ("calendar", "Calendar metrics"), ("panel", "Panel metrics"),
                           ("launcher", "Launcher metrics")):
        block = scale.get(surface, {})
        if not block:
            continue
        lines += ["", f"    // {label}"]
        for k, v in block.items():
            kind = "real" if isinstance(v, float) else "int"
            # camel(), not capitalize(): "logoSection" must stay barLogoSection.
            lines.append(f"    readonly property {kind} {surface}{k[:1].upper() + k[1:]}: {v}")
    lines += ["", "    // Type"]
    lines.append(f'    readonly property string fontSans: "{typo["family"]["sans"]}"')
    lines.append(f'    readonly property string fontMono: "{typo["family"]["mono"]}"')
    lines.append(f'    readonly property string fontIcons: "{typo["family"]["icons"]}"')
    for k, v in typo["size"].items():
        lines.append(f"    readonly property int size{k.capitalize()}: {v}")
    for k, v in typo.get("lock", {}).items():
        lines.append(f"    readonly property int lock{k[:1].upper() + k[1:]}Size: {v}")
    for k, v in typo.get("bar", {}).items():
        lines.append(f"    readonly property int bar{k.capitalize()}Size: {v}")
    for k, v in typo.get("tracking", {}).items():
        lines.append(f"    readonly property real tracking{k.capitalize()}: {v}")
    # Curves as cubic-bezier control points, so a QML animation eases with the
    # same curve the compositor uses instead of Qt's default.
    curves = motion.get("curves", {})
    if curves:
        lines += ["", "    // Motion curves (cubic-bezier control points)"]
        for name, points in curves.items():
            flat = [str(float(v)) for point in points for v in point]
            lines.append(f"    readonly property var curve{name[:1].upper() + name[1:]}: [{', '.join(flat)}]")

    panel = motion.get("panel", {})
    if panel:
        # One in/out for the launcher and every panel under it: a compositor slide
        # is proportional to the surface's height, so two panels of different
        # sizes travel at different speeds for the same duration.
        lines += ["", "    // Panel motion (the same for every Quickshell surface)"]
        lines.append(f"    readonly property int panelInMs: {panel['in']['ms']}")
        lines.append(f"    readonly property int panelOutMs: {panel['out']['ms']}")
        rest = panel["restScale"]
        lines.append(f"    readonly property real panelRestScale: {rest}")
        for side in ("In", "Out"):
            points = motion["curves"][panel[side.lower()]["curve"]]
            flat = [str(float(v)) for point in points for v in point]
            lines.append(f"    readonly property var panel{side}Curve: [{', '.join(flat)}]")

    durations = sorted(leaf["ms"] for leaf in motion["leaves"])
    lines += [
        "",
        "    // Motion (ms, the same leaves the compositor animates)",
        f"    readonly property int motionFast: {durations[0]}",
        f"    readonly property int motionBase: {durations[len(durations) // 2]}",
        f"    readonly property int motionSlow: {durations[-1]}",
        "}",
        "",
    ]
    return "\n".join(lines)


def starship(p: dict[str, str], name: str, mode: str) -> str:
    text = (TEMPLATES / "starship.toml").read_text()
    roles = {
        "ink": p["text/ink"],
        "error": p["signal/red"],
        "muted": p["text/inkMuted"],
        "warning": p["signal/yellow"],
        "info": p["reading/cyan"],
    }
    for key, value in roles.items():
        text = text.replace("{{" + key + "}}", value)
    return text.replace(
        "# Rendered by scripts/theme/apply.py from theme/templates/starship.toml - do not edit.",
        f"# Generated from theme/templates/starship.toml by scripts/theme/apply.py ({name} · {mode}).",
    )


def arch_mark(p: dict[str, str]) -> str:
    """The Arch mark as a template: the artwork is the sheet's, the ink is the palette's."""
    text = (TEMPLATES / "arch.svg").read_text()
    return text.replace("{{ink}}", p["text/ink"])


def wallpaper_svg(p: dict[str, str], name: str, mode: str) -> str:
    text = (TEMPLATES / "wallpaper.svg").read_text()
    return (text.replace("{{title}}", f"{name} · {mode}")
                .replace("{{surface}}", p["surface/base"])
                .replace("{{ink}}", p["text/ink"]))


def ensure_wiring(mode: str, slug: str) -> list[str]:
    """A generated file nobody includes is dead weight: keep the include and the mode."""
    notes = []
    kitty = REPO / "config/kitty/kitty.conf"
    text = kitty.read_text()
    if "include theme.conf" not in text:
        text = text.replace("# Copy on select", "# Theme (generated by scripts/theme/apply.py)\ninclude theme.conf\n\n# Copy on select", 1)
        kitty.write_text(text)
        notes.append("kitty.conf: restored `include theme.conf`")
    for path in ("config/gtk-3.0/settings.ini", "config/gtk-4.0/settings.ini"):
        f = REPO / path
        text = f.read_text()
        flag = "1" if mode == "dark" else "0"
        new = re.sub(r"gtk-application-prefer-dark-theme=\d",
                     f"gtk-application-prefer-dark-theme={flag}", text)
        if new != text:
            f.write_text(new)
            notes.append(f"{path}: Adwaita {mode}")
    # Type is a theme token too: the terminal and herdr set no family or size of their own.
    typo = json.loads(TYPO.read_text())
    kitty_conf = REPO / "config/kitty/kitty.conf"
    text = kitty_conf.read_text()
    new = re.sub(r"(?m)^font_family\s+.*$", f"font_family      {typo['family']['mono']}", text)
    new = re.sub(r"(?m)^font_size\s+.*$", f"font_size        {typo['size']['terminal']}", new)
    if new != text:
        kitty_conf.write_text(new)
        notes.append("config/kitty/kitty.conf: font from theme/typography.json")

    # herdr names a theme per appearance: the mode and the slug both have to reach it.
    herdr_settings = REPO / "config/herdr-app/settings.json"
    data = json.loads(herdr_settings.read_text())
    wanted = {"light": f"{slug}-light", "dark": f"{slug}-dark"}
    want_font = {"font": typo["family"]["mono"], "ui_font": typo["family"]["mono"],
                 "font_size": typo["size"]["caption"]}
    stale = (data.get("appearance") != mode or data.get("theme") != wanted
             or any(data.get(k) != v for k, v in want_font.items()))
    if stale:
        data["appearance"] = mode
        data["theme"] = wanted
        data.update(want_font)
        herdr_settings.write_text(json.dumps(data, indent=2) + "\n")
        notes.append(f"config/herdr-app/settings.json: {mode}, themes {slug}-*, type from typography.json")
    return notes


def rasterise(svgs: list[str]) -> int:
    """A wallpaper is only usable as a PNG: Quickshell fills the output with it."""
    if not shutil.which("rsvg-convert"):
        print("rsvg-convert missing: wallpapers left as SVG", file=sys.stderr)
        return 0
    done = 0
    for rel in svgs:
        subprocess.run(["rsvg-convert", "-w", "1920", "-h", "1080",
                        "-o", str((REPO / rel).with_suffix(".png")), str(REPO / rel)],
                       check=True)
        done += 1
    return done


def live_path(rel: str) -> Path | None:
    """Where a generated file is read from at runtime, per application.
    None means the file already lives where it is read (~/.wallpapers is a symlink
    to the repo): copying it would land somewhere nobody reads."""
    if rel.startswith("config/hermes/"):
        # Hermes keeps its skins under $HERMES_HOME, not under ~/.config.
        return Path.home() / ".hermes" / rel[len("config/hermes/"):]
    if not rel.startswith("config/"):
        return None
    return Path.home() / ".config" / rel[len("config/"):]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", default=None, help="light or dark; overrides the palette default")
    ap.add_argument("--check", action="store_true", help="report drift, write nothing")
    ap.add_argument("--deploy", action="store_true", help="copy the rendered files into ~/.config")
    args = ap.parse_args()

    palette = json.loads(PALETTE.read_text())
    mode = args.mode or palette.get("default", "dark")
    slug = palette["slug"]
    if mode not in palette["modes"]:
        print(f"unknown mode {mode!r}; palette has {list(palette['modes'])}", file=sys.stderr)
        return 2

    bad = []
    for m, values in palette["modes"].items():
        bad += invariants(values, m)
    if bad:
        print("palette breaks its own invariants:", file=sys.stderr)
        for line in bad:
            print("  " + line, file=sys.stderr)
        return 1

    files = render(mode)
    drift = [rel for rel, body in files.items()
             if not (REPO / rel).exists() or (REPO / rel).read_text() != body]
    if args.check:
        for rel in drift:
            print(f"drift: {rel}")
        print(f"mode {mode} · {len(files) - len(drift)}/{len(files)} in sync")
        return 1 if drift else 0

    for rel, body in files.items():
        path = REPO / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
    for note in ensure_wiring(mode, slug):
        print(note)
    rasterised = rasterise([rel for rel in files if rel.startswith("wallpapers/")])
    print(f"rendered {len(files)} files · mode {mode} · {len(drift)} changed · {rasterised} wallpapers rasterised")

    if args.deploy:
        deploy = list(files) + ["config/gtk-3.0/settings.ini", "config/gtk-4.0/settings.ini"]
        for rel in deploy:
            live = live_path(rel)
            if live is None:
                continue
            if live.exists() and live.resolve() == (REPO / rel).resolve():
                print(f"in place {live}")  # config/<app> is already a symlink to the repo
                continue
            live.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / rel, live)
            print(f"deployed {live}")
        print("reload: hyprctl reload · open a new terminal · restart GTK apps")
        print("ports: a long-lived xdg-desktop-portal keeps the CSS it read at "
              "start, so file choosers stay on the old palette until "
              "`systemctl --user restart xdg-desktop-portal-gtk xdg-desktop-portal`")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
