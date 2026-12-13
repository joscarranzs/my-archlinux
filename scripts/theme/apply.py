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
        "docs/typography.md": typography_doc(typo),
        "docs/icons.md": icons_doc(scale, typo),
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


ICONS = REPO / "theme" / "icons.json"


def icon_optics() -> dict[str, float]:
    """The measured optical factor per glyph, from theme/icons.json.

    Material draws every system icon on a 24 dp grid with a 20 dp live area and
    fits it to one of four keylines (18 square, 20 circle, 16x20, 20x16), so the
    ink differs by design. The factor brings a glyph to the same inked area as its
    neighbours; `scripts/icon_metrics.py` measures it and this file only reads it.
    """
    if not ICONS.exists():
        return {}
    data = json.loads(ICONS.read_text())
    return {name: g["optics"] for name, g in data.get("glyphs", {}).items()}


def icon_coverage() -> list[str]:
    """Glyphs a surface names but the table has never measured."""
    known = set(icon_optics())
    used: set[str] = set()
    for qml in (REPO / "config" / "quickshell").rglob("*.qml"):
        used |= set(re.findall(r'glyph:\s*"([a-z][a-z0-9_]*)"', qml.read_text()))
    return sorted(used - known)


def font_factor(typo: dict, scale: float | None = None) -> float:
    """How much the type ladder shrinks for a display scale.

    A compositor scale multiplies every logical pixel, type included, so at 150 % an
    11 px label is drawn 50 % larger — the panels then look like a zoomed screenshot
    rather than a denser screen. The standards do not shrink text on their own (CSS
    px, sp = dp x fontScale and the GNOME/Windows factors all scale type 1:1 with
    geometry), so the factor here is a deliberate density choice: geometric between
    1:1 and physical parity on a 157 PPI panel, i.e. s^-0.2. The rungs are written out
    in typography.json so the table can be read without the algebra; the exponent is
    only the fallback for a scale that is not on a rung.
    """
    display = typo.get("display", {})
    wanted = float(display.get("scale", 1) if scale is None else scale)
    rung = display.get("ladder", {}).get(f"{wanted:g}")
    if rung is not None:
        return float(rung)
    return round(wanted ** -float(display.get("compensation", 0.2)), 3)


def sized(typo: dict, base: float, scale: float | None = None) -> int:
    """A ladder step at its rendered size, for the display scale in use.

    Rounded to whole pixels — a 9.94 px label never reaches a screen, and every
    surface would round it differently — and held at the ladder's floor: below about
    9 px a 11 px design step stops being text and becomes a smudge, which no amount
    of harmony is worth.
    """
    floor = int(typo.get("display", {}).get("floor", 1))
    return max(floor, round(base * font_factor(typo, scale)))


def typography_table(typo: dict) -> tuple[list[str], list[list[str]]]:
    """The rendered ladder at every rung, as (header, rows of text, values).

    One row per role and one column per rung, so the question "what does a caption
    render at 175 %" is read off a table instead of recomputed by hand.
    """
    rungs = typo.get("display", {}).get("ladder", {})
    active = float(typo.get("display", {}).get("scale", 1))
    header = ["role", "base"] + [f"{float(r):g}x" for r in rungs]
    rows = []
    for role, base in typo["size"].items():
        line = [f"`{role}`", str(base)]
        for r in rungs:
            value = sized(typo, base, float(r))
            line.append(f"**{value}**" if abs(float(r) - active) < 0.001 else str(value))
        rows.append(line)
    return header, rows


def typography_doc(typo: dict) -> str:
    """docs/typography.md: where the numbers come from and what they render."""
    display = typo.get("display", {})
    active = float(display.get("scale", 1))
    floor = int(display.get("floor", 1))
    header, rows = typography_table(typo)

    widths = [max(len(str(row[i])) for row in [header] + rows) for i in range(len(header))]
    def line(cells: list[str]) -> str:
        return "| " + " | ".join(str(c).ljust(widths[i]) for i, c in enumerate(cells)) + " |"

    table = [line(header), "|" + "|".join("-" * (w + 2) for w in widths) + "|"]
    table += [line(row) for row in rows]

    collisions = []
    for r in display.get("ladder", {}):
        seen = {}
        for role, base in typo["size"].items():
            value = sized(typo, base, float(r))
            seen.setdefault(value, []).append(role)
        for value, roles in seen.items():
            if len(roles) > 1:
                collisions.append(f"at {float(r):g}x, {', '.join(roles)} all render {value} px")

    return "\n".join([
        "# Typography and the display scale",
        "",
        "Generated by `scripts/theme/apply.py` from `theme/typography.json` — do not edit.",
        "",
        "## What the standards say",
        "",
        "- **Text scales with the display scale, 1:1.** CSS px, Android's `sp = dp × fontScale`",
        "  and the GNOME/Windows scale factors all multiply type and geometry together; the",
        "  only knob that moves text alone is the user's own font-size preference.",
        "- **There is no standard size per scale.** WCAG 1.4.4 sets no minimum: it requires",
        "  that text can reach 200 % without loss. Section 508 suggests 11–12 pt (15–16 px)",
        "  for body copy on a 96 DPI reference. Material's smallest step is `label-small`",
        "  at 11 sp, with `body-small` 12 sp and `body` 14–16 sp.",
        "- **96 DPI is the reference density** where ~12 pt reads comfortably (Arch Wiki,",
        "  HiDPI). This panel is 157 PPI, so at any scale the effective density is",
        "  157 ÷ scale: 105 DPI at 150 %, 78 DPI at 200 %.",
        "",
        "## The rule here",
        "",
        f"A display scale of **{active:g}** is in use. Text is drawn at the ladder size",
        f"multiplied by **{font_factor(typo):.3f}**, the rung for that scale, and never below",
        f"**{floor} px**. The factor sits geometrically between the two references that mean",
        "something: 1.0 (text grows with the boxes, the platform default) and the physical",
        "parity value `157 ÷ (96 × scale)` (text keeps the size it has on a 96 DPI screen).",
        "The result is type that grows with the screen but slower than the geometry, so a",
        "panel keeps its density while the text stays comfortable.",
        "",
        "| scale | factor | effective density | text vs 100 % | boxes vs 100 % |",
        "|---|---|---|---|---|",
        *[
            f"| {float(r):g}x | {v} | {157 / float(r):.0f} DPI | {float(r) * float(v) * 100:.0f} % | {float(r) * 100:.0f} % |"
            for r, v in display.get("ladder", {}).items()
        ],
        "",
        "## The rendered ladder",
        "",
        "Logical pixels; the compositor multiplies them by the scale. The active column is",
        "in bold.",
        "",
        *table,
        "",
        f"Floor: nothing goes under {floor} px. Geometry (rows, padding, tracks, icon sizes)",
        "is not touched by the factor — it is not type, and a panel's box is defined by its",
        "frame.",
        "",
    ] + ([
        "## Where rounding collides",
        "",
        *[f"- {line}" for line in collisions],
        "",
        "Two roles landing on the same pixel is the integer grid, not a mistake: they are",
        "never set side by side, and forcing them apart would invent a step the sheet does",
        "not have.",
        "",
    ] if collisions else []))



def icons_doc(scale: dict, typo: dict) -> str:
    """docs/icons.md: the icon ladder and the optical correction, as a table.

    An icon font draws every glyph inside the same em, but the ink does not fill
    it: a speaker covers 0.80 of the width, a battery 0.96 by 0.54. Set at one
    pixel size a run looks uneven, so each glyph carries the factor that lands its
    ink in the same square — measured from the font, not eyeballed.
    """
    rungs = typo.get("display", {}).get("ladder", {})
    active = float(typo.get("display", {}).get("scale", 1))
    roles = []
    for surface, block in scale.items():
        if not isinstance(block, dict):
            continue
        for key, value in block.items():
            if (key in ("glyph", "icon") or key.startswith("icon")) and isinstance(value, int):
                roles.append((f"`{surface}.{key}`", value))
    header = ["token", "base"] + [f"{float(r):g}x" for r in rungs]
    rows = []
    for name, base in roles:
        line = [name, str(base)]
        for r in rungs:
            value = max(1, round(base * font_factor(typo, float(r))))
            line.append(f"**{value}**" if abs(float(r) - active) < 0.001 else str(value))
        rows.append(line)

    widths = [max(len(str(row[i])) for row in [header] + rows) for i in range(len(header))]
    def line(cells):
        return "| " + " | ".join(str(c).ljust(widths[i]) for i, c in enumerate(cells)) + " |"
    table = [line(header), "|" + "|".join("-" * (w + 2) for w in widths) + "|"]
    table += [line(row) for row in rows]

    measured = {}
    if ICONS.exists():
        measured = json.loads(ICONS.read_text()).get("glyphs", {})
    bar_icon = scale.get("bar", {}).get("icon", 16)
    icons_rendered = max(1, round(bar_icon * font_factor(typo)))
    eye = ["| glyph | ink (w x h em) | kind | optics | rendered | envelope |",
           "|---|---|---|---|---|---|"]
    for glyph, g in sorted(measured.items()):
        em = round(icons_rendered * g["optics"])
        eye.append(f"| `{glyph}` | {g['w']:.2f} x {g['h']:.2f} | {g['kind']} | "
                   f"{g['optics']} | {em} px | {g['w'] * em:.1f} x {g['h'] * em:.1f} |")

    return "\n".join([
        "# Icons and the display scale",
        "",
        "Generated by `scripts/theme/apply.py` — do not edit.",
        "",
        "## The rule",
        "",
        "Icons follow the same ladder as type: the display factor that keeps a dense",
        "desktop's type from turning into a zoomed screenshot also keeps its icons from",
        "outgrowing their labels. On top of that, every glyph carries an optical factor",
        "measured from the font: Material Symbols fills the em unevenly, so at one pixel",
        "size a speaker reads smaller than a sun. The factor lands every glyph's ink in",
        "the same square, which is what makes a run look even.",
        "",
        "## Size per display scale",
        "",
        "Logical pixels; the compositor multiplies them by the scale. Active column in",
        "bold.",
        "",
        *table,
        "",
        "## The optical correction (bar tray, at the active scale)",
        "",
        "Material draws on a 24 dp grid with a 20 dp live area and fits every glyph to",
        "one of four keylines — 18 square, 20 circle, 16 x 20 portrait, 20 x 16",
        "landscape — so ink differs by design and one pixel size cannot be even. The",
        "table is measured from the font at the weight the bar uses; `optics` brings a",
        "glyph to the same inked area as its neighbours. A `mark` is small by function",
        "(a chevron, a dropdown arrow) and is deliberately left alone.",
        "",
        *eye,
        "",
    ])


def display_scale_drift() -> str:
    """The monitor rule and the type ladder must agree about the scale.

    typography.json decides how much type shrinks for a scale; monitors.lua decides
    the scale itself. If the two disagree the desktop runs at one scale with type
    sized for another, which reads as "the fonts are wrong" with no obvious cause.
    """
    typo = json.loads(TYPO.read_text())
    wanted = float(typo.get("display", {}).get("scale", 1))
    rules = REPO / "config/hypr/monitors.lua"
    if not rules.exists():
        return ""
    for line in rules.read_text().splitlines():
        code = line.split("--", 1)[0]
        if "hl.monitor(" not in code:
            continue
        found = re.search(r"scale\s*=\s*([0-9.]+)", code)
        if found and abs(float(found.group(1)) - wanted) < 0.001:
            return ""
    return (f"typography.display.scale is {wanted:g} but no active hl.monitor rule in "
            f"config/hypr/monitors.lua uses it")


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
                           ("launcher", "Launcher metrics"), ("volume", "Volume metrics"),
                           ("osd", "OSD metrics"), ("ai", "AI panel metrics"),
                           ("brightness", "Brightness metrics"), ("wifi", "WiFi metrics"),
                           ("monitor", "Monitor metrics"), ("battery", "Battery metrics"),
                           ("power", "Session and power metrics")):
        block = scale.get(surface, {})
        if not block:
            continue
        lines += ["", f"    // {label}"]
        for k, v in block.items():
            # camel(), not capitalize(): "logoSection" must stay barLogoSection.
            name = f"{surface}{k[:1].upper() + k[1:]}"
            if isinstance(v, list):
                # A small list of numbers is one metric (the wifi signal bars), and a
                # surface that rebuilt it from a formula would own a second scale.
                lines.append(f"    readonly property var {name}: {json.dumps(v)}")
                continue
            if isinstance(v, dict):
                # A named step per glyph: an icon font draws every glyph inside the
                # same em but the ink does not fill it, so the correction belongs in
                # the tokens as a table, not as a number in a surface.
                lines.append(f"    readonly property var {name}: {json.dumps(v)}")
                continue
            kind = "real" if isinstance(v, float) else "int"
            is_icon = k in ("glyph", "icon") or (k.startswith("icon") and k != "iconOptics")
            if is_icon and isinstance(v, int):
                # An icon is drawn against type, not against the box it sits in: if
                # the ladder comes down for a denser screen and the glyph stays, the
                # icon outweighs its label. Same factor, same rounding, and the
                # distance stays a whole pixel so the font atlas is not resampled.
                v = max(1, round(v * font_factor(typo)))
            lines.append(f"    readonly property {kind} {name}: {v}")
    optics = icon_optics()
    if optics:
        lines += ["", "    // Icons: measured optical factor per glyph (equal inked area)"]
        lines.append(f"    readonly property var iconOptics: {json.dumps(dict(sorted(optics.items())))}")
    lines += ["", "    // Type"]
    lines.append(f'    readonly property string fontSans: "{typo["family"]["sans"]}"')
    lines.append(f'    readonly property string fontMono: "{typo["family"]["mono"]}"')
    lines.append(f'    readonly property string fontIcons: "{typo["family"]["icons"]}"')
    # The scale the desktop runs at, and the factor the ladder was cut by for it.
    # Exposed so a surface can reason about density instead of guessing from widths.
    lines.append(f'    readonly property real displayScale: {float(typo.get("display", {}).get("scale", 1)):g}')
    lines.append(f'    readonly property real fontScale: {font_factor(typo)}')
    for k, v in typo["size"].items():
        lines.append(f"    readonly property int size{k.capitalize()}: {sized(typo, v)}")
    for k, v in typo.get("lock", {}).items():
        lines.append(f"    readonly property int lock{k[:1].upper() + k[1:]}Size: {sized(typo, v)}")
    for k, v in typo.get("bar", {}).items():
        lines.append(f"    readonly property int bar{k.capitalize()}Size: {sized(typo, v)}")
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
    new = re.sub(r"(?m)^font_size\s+.*$", f"font_size        {sized(typo, typo['size']['terminal'])}", new)
    if new != text:
        kitty_conf.write_text(new)
        notes.append("config/kitty/kitty.conf: font from theme/typography.json")

    # herdr names a theme per appearance: the mode and the slug both have to reach it.
    herdr_settings = REPO / "config/herdr-app/settings.json"
    data = json.loads(herdr_settings.read_text())
    wanted = {"light": f"{slug}-light", "dark": f"{slug}-dark"}
    want_font = {"font": typo["family"]["mono"], "ui_font": typo["family"]["mono"],
                 "font_size": sized(typo, typo["size"]["caption"])}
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


def greeter_drift(slug: str) -> list[str]:
    """Installed greeter files that no longer match the render.

    SDDM runs as its own user and $HOME is 0700, so the theme cannot be a
    symlink: `scripts/sddm/install-theme.sh` copies it into /usr/share and that
    copy is a build artifact. It only moves when the script runs, which is
    exactly how the login screen once sat two days behind its source. Unreadable
    or absent means "not installed here", not drift.
    """
    src = REPO / "config" / "sddm" / "themes" / slug
    dst = Path("/usr/share/sddm/themes") / slug
    if not src.is_dir() or not dst.is_dir():
        return []
    try:
        behind = []
        for path in sorted(src.iterdir()):
            if not path.is_file():
                continue
            other = dst / path.name
            if not other.is_file() or other.read_bytes() != path.read_bytes():
                behind.append(str(other))
        return behind
    except PermissionError:
        return []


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

    # The scale the type is cut for and the scale the compositor runs at are one
    # decision written in two files; a mismatch ships fonts sized for another screen.
    uncovered = icon_coverage()
    if uncovered:
        print("glyphs with no measured optics in theme/icons.json: "
              + ", ".join(uncovered), file=sys.stderr)
        print("  run scripts/icon_metrics.py after adding them to GLYPHS", file=sys.stderr)
        return 1

    mismatch = display_scale_drift()
    if mismatch:
        print(mismatch, file=sys.stderr)
        return 1

    files = render(mode)
    drift = [rel for rel, body in files.items()
             if not (REPO / rel).exists() or (REPO / rel).read_text() != body]
    if args.check:
        for rel in drift:
            print(f"drift: {rel}")
        behind = greeter_drift(slug)
        for path in behind:
            print(f"drift: {path} — sudo scripts/sddm/install-theme.sh")
        stale = f" · greeter install {len(behind)} file(s) behind" if behind else ""
        print(f"mode {mode} · {len(files) - len(drift)}/{len(files)} in sync{stale}")
        return 1 if drift or behind else 0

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
