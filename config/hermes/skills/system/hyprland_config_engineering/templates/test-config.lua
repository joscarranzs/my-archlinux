-- Side-effect-free smoke config for validation:
--   hyprland --verify-config -c /absolute/path/test-config.lua
-- Do NOT add top-level hl.exec_cmd or autoexec here: --verify-config
-- evaluates the Lua and would spawn those processes.

hl.config({
    general = { layout = "scrolling", gaps_in = 4, border_size = 2 },
    decoration = { rounding = 8 },
})

hl.monitor({
    output = "eDP-1",
    mode = "1920x1080@60",
    position = "auto",
    scale = 1.5,
})

hl.env("GDK_SCALE", "1")

hl.bind("SUPER + RETURN", hl.dsp.exec_cmd("kitty"))
hl.bind("SUPER + Q", hl.dsp.window.close())
hl.bind("SUPER + 1", hl.dsp.focus({ workspace = 1 }))

hl.window_rule({
    name = "float-pip",
    match = { class = "^(mpv)$" },
    float = true,
    center = true,
})

hl.layer_rule({
    name = "no-anim-test",
    match = { namespace = "^test$" },
    no_anim = true,
})
