local mainMod = "SUPER"
local home = os.getenv("HOME") or ""

-- Load a satellite config and report a failure instead of aborting the reload.
-- Hyprland does not auto-load *.lua from the config directory, so every file
-- that has to take effect must be loaded here.
local function load(name)
    local ok, err = pcall(dofile, home .. "/.config/hypr/" .. name .. ".lua")
    if not ok then
        print(name .. ".lua failed: " .. tostring(err))
    end
end

-- Monitors first: hl.env() only reaches processes spawned after this point.
load("monitors")

hl.config({
    input = {
        kb_layout = "us",
        follow_mouse = 1,
    },
    general = {
        layout = "scrolling",
    },
    scrolling = {
        column_width = 1.0,
        fullscreen_on_one_column = true,
        wrap_focus = false,
        wrap_swapcol = false,
    },
})

hl.config({
    misc = {
        enable_anr_dialog = false,
        disable_hyprland_logo = true,
        force_default_wallpaper = 0,
        disable_splash_rendering = true,
        disable_hyprland_guiutils_check = true,
        disable_scale_notification = true,
        disable_watchdog_warning = true,
        disable_xdg_env_checks = true,
    },
})

hl.config({
    render = {
        direct_scanout = true,
    },
})


hl.bind(mainMod .. " + RETURN", hl.dsp.exec_cmd("kitty"))
hl.bind(mainMod .. " + E", hl.dsp.exec_cmd("nautilus --new-window"))
hl.bind(mainMod .. " + B", hl.dsp.exec_cmd("chromium"))
hl.bind(mainMod .. " + SPACE", hl.dsp.exec_cmd(home .. "/.scripts/session/launcher.sh toggle"))
-- The network panel: a click on the bar's wifi glyph takes the same path.
hl.bind(mainMod .. " + N", hl.dsp.exec_cmd(home .. "/.scripts/session/wifi.sh toggle"))
-- The session menu: lock, log out, suspend, restart and shut down in one card.
hl.bind(mainMod .. " + ESCAPE", hl.dsp.exec_cmd(home .. "/.scripts/session/power.sh toggle"))
hl.bind(mainMod .. " + CTRL + L", hl.dsp.exec_cmd("qs ipc -c lock call lock lock"))
hl.bind(mainMod .. " + CTRL + RETURN", hl.dsp.exec_cmd("kitty herdr"))
hl.bind(mainMod .. " + Q", hl.dsp.window.close())
hl.bind(mainMod .. " + M", hl.dsp.exit())
hl.bind(mainMod .. " + BackSpace", hl.dsp.exit())
hl.bind(mainMod .. " + V", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mainMod .. " + F", hl.dsp.window.fullscreen())

-- Screenshot: crop overlay (region/window/output) plus the annotation editor.
-- The same key opens and closes it.
hl.bind("PRINT", hl.dsp.exec_cmd("omasnap"))
hl.bind("F12", hl.dsp.exec_cmd("omasnap"))

-- Media keys: the volume pair steps the sink and raises the capsule. The script
-- forwards to the surface, which owns the step, the level and the timing.
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd(home .. "/.scripts/session/volume-keys.sh up"))
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd(home .. "/.scripts/session/volume-keys.sh down"))
hl.bind("XF86AudioMute", hl.dsp.exec_cmd(home .. "/.scripts/session/volume-keys.sh mute"))

-- Brightness keys: the same shape, one capsule of its own. The surface writes the
-- level through logind and floors it at the token, so the screen cannot go black.
hl.bind("XF86MonBrightnessUp", hl.dsp.exec_cmd(home .. "/.scripts/session/brightness-keys.sh up"))
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd(home .. "/.scripts/session/brightness-keys.sh down"))

-- No animation on the capture overlay.
-- Do NOT add no_screen_share: Hyprland paints the excluded layer black and the
-- crop comes out empty.
hl.layer_rule({
    name = "screenshot-overlay-no-anim",
    match = { namespace = "^omasnap$" },
    no_anim = true,
})

-- The Quickshell surfaces (bar, panels, launcher, lockscreen, wallpaper) were
-- removed on this branch. Their binds, their exec lines and the lid-close flow
-- that waited on the lock surface come back with the rebuild; SUPER+CTRL+L and
-- `switch:on:Lid Switch` are gone until a locker exists again.

-- Focus and reorder windows in scrolling layout
hl.bind(mainMod .. " + left",  hl.dsp.layout("focus l"))
hl.bind(mainMod .. " + right", hl.dsp.layout("focus r"))
hl.bind(mainMod .. " + up",    hl.dsp.layout("focus u"))
hl.bind(mainMod .. " + down",  hl.dsp.layout("focus d"))

hl.bind(mainMod .. " + SHIFT + left",  hl.dsp.layout("swapcol l"))
hl.bind(mainMod .. " + SHIFT + right", hl.dsp.layout("swapcol r"))

-- Workspaces 1-5 only (no 0, no beyond 5)
for i = 1, 5 do
    local key = tostring(i)
    hl.bind(mainMod .. " + " .. key, hl.dsp.focus({ workspace = i }))
    hl.bind(mainMod .. " + SHIFT + " .. key, hl.dsp.window.move({ workspace = i }))
end

-- Everything visual is generated from theme/*.json by scripts/theme/apply.py; this
-- file only loads it and declares structure (layout, binds, rules, env).
--   theme.lua       colours: window borders + desktop background  <- theme/palette.json
--   look.lua        gaps, border size, rounding, opacity, effects <- theme/look.json
--   animations.lua  curves and per-leaf timings                   <- theme/motion.json
load("theme")
load("look")
load("animations")

-- Wallpaper (Quickshell): the desktop itself, one background layer per output,
-- filled with the palette's wallpaper. It is the first surface of the rebuild.
hl.exec_cmd(home .. "/.scripts/session/wallpaper.sh &")

-- Launcher (Quickshell): a 728 × 400 overlay that starts hidden. The keybind
-- toggles the running instance over IPC instead of spawning one per press.
hl.exec_cmd(home .. "/.scripts/session/launcher.sh &")

-- Calendar (Quickshell): the month panel, started hidden for the same reason —
-- the clock's click finds a live IPC instead of paying a cold start.
hl.exec_cmd(home .. "/.scripts/session/calendar.sh &")

-- Volume (Quickshell): the speaker glyph's panel, hidden at start for the same
-- reason. It reads PipeWire through scripts/session/volume-state.py.
hl.exec_cmd(home .. "/.scripts/session/volume.sh &")

-- Volume capsule (Quickshell): the media keys' OSD, hidden until a key asks.
hl.exec_cmd(home .. "/.scripts/session/volume-keys.sh &")

-- Brightness (Quickshell): the brightness glyph's panel, hidden at start for the
-- same reason. It reads sysfs through scripts/session/brightness-state.py and
-- writes through logind, because sysfs is root-owned and brightnessctl is absent.
hl.exec_cmd(home .. "/.scripts/session/brightness.sh &")

-- Brightness capsule (Quickshell): the brightness keys' OSD, hidden until a key
-- asks. Separate config from the panel, like the volume pair.
hl.exec_cmd(home .. "/.scripts/session/brightness-keys.sh &")

-- AI (Quickshell): the neurology glyph's panel. It reads tokens.py, which owns the
-- Nous and OpenCode calls, so this line starts a surface and nothing else.
hl.exec_cmd(home .. "/.scripts/session/ai.sh &")

-- Wifi (Quickshell): the wifi glyph's panel. It reads nmcli through
-- scripts/session/wifi-state.py; the scanner only runs while the panel is open.
hl.exec_cmd(home .. "/.scripts/session/wifi.sh &")

-- Monitor (Quickshell): the monitor glyph's panel — outputs and the scale ladder.
-- It reads Quickshell.Hyprland and writes through the Lua API (hl.monitor).
hl.exec_cmd(home .. "/.scripts/session/monitor.sh &")

-- Battery (Quickshell): the battery glyph's panel — level, track, power profiles and
-- the pack's readouts. It reads upower through battery-state.py (this pack publishes
-- no power_now or design_capacity) and writes the profile with powerprofilesctl.
hl.exec_cmd(home .. "/.scripts/session/battery.sh &")

-- Session and power (Quickshell): the five ways out, with what each costs on the
-- row's right rail. It reads power-state.py (uptime, windows, apps, battery,
-- kernel) and builds the argv only — nothing runs until a row is confirmed.
hl.exec_cmd(home .. "/.scripts/session/power.sh &")

-- Top bar (Quickshell): a 28 px strip that reserves its own height, so every
-- window starts below it. Guarded, because a reload re-runs this line.
hl.exec_cmd(home .. "/.scripts/session/bar.sh &")

-- Lock surface (Quickshell): started idle at login, engaged by SUPER+CTRL+L.
-- A lock that spawns on demand paints after the compositor has already hidden
-- the session, which is a black frame, not a lock.
hl.exec_cmd(home .. "/.scripts/session/lock.sh &")

-- Captive-portal watcher: when NetworkManager reports connectivity 'portal'
-- (open wifi gated by a login page, e.g. the university student network), it
-- finds the probe's redirect and opens it in the browser. The lock dedupes
-- with a manual run; `captive-portal.sh open` forces it, `status` inspects it.
hl.exec_cmd(home .. "/.scripts/session/captive-portal.sh &")

hl.config({ xwayland = { force_zero_scaling = true } })

-- File chooser dialogs: the xdg-desktop-portal-gtk picker (what browsers,
-- Flatpak and portal-aware apps open) is a plain toplevel, so the scrolling
-- layout tiles it full-width and it overflows this 1280x720 logical screen.
-- Float it, give it a sane size and always center it.
hl.window_rule({
    name = "file-chooser-portal",
    match = { class = "^(xdg-desktop-portal-gtk)$" },
    float = true,
    center = true,
    size = { "monitor_w * 0.7", "monitor_h * 0.75" },
})

-- Same treatment for native GTK file dialogs (GTK3/GTK4 apps that do not go
-- through the portal). Static rules match the initial title, hence the anchor.
hl.window_rule({
    name = "file-chooser-gtk-native",
    match = {
        initial_title = "^(Open File|Open Files|Save File|Save As|Select Folder|Select a Folder|Choose a Folder|Choose File|Abrir archivo|Abrir archivos|Guardar como|Guardar archivo|Seleccionar carpeta|Seleccionar archivo)$",
    },
    float = true,
    center = true,
    size = { "monitor_w * 0.7", "monitor_h * 0.75" },
})
-- Wayland defaults for processes Hyprland spawns itself (binds, exec_cmd).
-- The same values live in ~/.config/environment.d/wayland.conf, which is what
-- the systemd user manager reads: Hyprland does not read environment.d and
-- systemd does not read hl.env(), so both files are needed. Keep them in sync.
hl.env("GDK_BACKEND", "wayland")
hl.env("QT_QPA_PLATFORM", "wayland")
hl.env("ELECTRON_OZONE_PLATFORM_HINT", "auto")
hl.env("MOZ_ENABLE_WAYLAND", "1")
hl.env("GDK_SCALE", "1")
hl.env("GDK_DPI_SCALE", "1")
hl.env("QT_QPA_PLATFORMTHEME", "gtk2")
