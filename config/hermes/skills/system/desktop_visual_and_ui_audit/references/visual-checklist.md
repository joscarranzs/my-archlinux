# Visual audit checklist

Manual passes for the Hyprland + Quickshell desktop. Run `scripts/visual_audit.py` first for geometry, fonts, contrast and drift, then walk this list with screenshots.

## Capture

```bash
hyprctl monitors -j | python3 -c "import json,sys; [print(m['name'], int(m['width']/m['scale']), 'x', int(m['height']/m['scale'])) for m in json.load(sys.stdin)]"
grim -o eDP-1 /tmp/desktop-eDP-1.png
grim -g "$(slurp)" /tmp/region.png            # region crop
```

Inspect each PNG with `vision_analyze`. Open each surface before capturing it: launcher, calendar, wifi, power, monitor, volume/brightness OSD, lock screen (`qs ipc -c <name> show` lists IPC targets; panels toggle through `qs ipc -c <name> call <target> <fn>`).

## Panel-by-panel checks

| Surface | Look for |
| --- | --- |
| Bar | Clock/workspace/tray labels clipped at edges; tray icons overlapping; bar height vs `scale.json` bar metrics; gap to screen edge |
| Launcher | Long app names clipped; selected row highlight radius vs cards; search field height; footer key hints cut |
| Calendar | Weekday header alignment; today marker contrast; grid overflow at bottom |
| Wifi / power / monitor | Long SSID/device names overflowing; popup height vs 720px logical height; rows with wrapped text |
| OSD (volume, brightness) | Track bar radius; icon centering; overlap with bar |
| Lock screen | Clock clipping; field width from `scale.json` lock metrics; input baseline |
| Wallpaper | Scaling mode vs monitor aspect; banding or blur at 1.5 scale |

## Typography

- Clipped text: labels must ellipsize (`elide: Text.ElideRight`) or wrap; hard clipping at a fixed width is a finding.
- Missing glyphs: tofu boxes or icon names rendered as words ("search", "wifi") mean the icon font is not resolving.
- Families: `fc-match -f '%{family}\n' "Inter"`, `"JetBrainsMono Nerd Font"`, `"Material Symbols Rounded"` must return the same family, not DejaVu/Noto fallback.
- Minimum size from `theme/typography.json`: nothing below 9 px; terminal runs at 10.
- Check the smallest labels (overline 9, hint 10, bar label 9) at 1.5 scale for legibility.

## Geometry, margins and radii

- Logical size on this box: 1280x720 for eDP-1 (1920x1080 at scale 1.5). Popups taller than that overflow.
- Layer surfaces from `hyprctl layers -j` must satisfy `x + w <= logical_width` and `y + h <= logical_height`.
- One surface per namespace; two `quickshell:bar` entries are the double-bar bug.
- Spacing steps and radii come from `theme/scale.json` (space 4/6/8/12/16/24/32; radius 2/4/6/8/12/16/full) and `theme/look.json` (gaps 4/8, rounding 6); a value between steps is a finding.
- Compare padding inside a panel with the bar's edge padding; mismatched insets read as misalignment.
- Hairline strokes (1px) at 1.5 scale must stay crisp; check the border colour from `palette.json`.

## Light and dark

- `python3 ~/.dotfiles/scripts/theme/apply.py --check` must report in sync before judging a mode.
- Switching mode writes files (`apply.py --mode light` / `--mode dark`); do it deliberately and re-check both.
- In each mode verify: text roles on base and raised >= 4.5:1, focus ring >= 3:1, disabled/faint readable, signal colours legible on their wash backgrounds.
- Check the launcher and lock screen in both modes, not only the bar.

## Where each fix belongs

| Finding | Owner |
| --- | --- |
| Palette or contrast | `theme/palette.json` + `apply.py` |
| Radius, spacing, metrics | `theme/scale.json` + `apply.py` |
| Hyprland gaps/rounding/border | `theme/look.json` + `apply.py` |
| Type ladder or families | `theme/typography.json` + `apply.py` |
| Panel layout, elide, sizes | QML under `config/quickshell/<name>/` via `quickshell_qml_development` |
| Runtime errors or duplicate instances | `system_and_dotfiles_functional_audit` |
