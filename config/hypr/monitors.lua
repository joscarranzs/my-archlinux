-- See https://wiki.hypr.land/Configuring/Basics/Monitors/
-- List current monitors and supported resolutions with: hyprctl monitors all

-- GDK_SCALE=1 keeps XWayland GTK apps from scaling twice; the compositor scale
-- below does the actual work. Mirrored in
-- ~/.config/environment.d/wayland.conf so systemd-started apps see it too.
hl.env("GDK_SCALE", "1")

-- This 1920x1080 panel reports ~157 DPI. The value is explicit to two places that
-- have to agree: this rule, and theme/typography.json's display.scale, which cuts
-- the type ladder for it (apply.py refuses to render when they disagree). At 150 %
-- the desktop works in 1536x864 logical pixels and type is drawn at 0.956 of the
-- ladder, so text grows 19 % while every box grows 25 %.
hl.monitor({ output = "eDP-1", mode = "1920x1080@60", position = "auto", scale = 1.25 })

-- Configure a specific monitor.
-- hl.monitor({ output = "DP-2", mode = "2560x1440@144", position = "0x0", scale = 1 })

-- Portrait/rotated secondary monitor (transform: 1 = 90°, 3 = 270°).
-- hl.monitor({ output = "DP-2", mode = "preferred", position = "auto", scale = 1, transform = 1 })
