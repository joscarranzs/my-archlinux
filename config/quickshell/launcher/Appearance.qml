import QtQuick
import Quickshell
import Quickshell.Io

// Design tokens for the launcher (MD3 roles mapped to the farline-dark palette).
// Generated from theme/colors.json + theme/look.json + theme/typography.json.
// Reuses the same roles as LockAppearance.qml so all Quickshell panels
// share one visual language. Names avoid the `on*` prefix reserved by QML.
QtObject {
    id: root
    // Color roles
    readonly property color surface: "#232529"
    readonly property color surfaceContainer: "#2e3035"
    readonly property color surfaceContainerHigh: "#393c42"
    readonly property color outline: "#393c42"
    readonly property color text: "#d6dcd9"
    readonly property color textFaint: "#797c80"
    readonly property color textMuted: "#b7babf"
    // accent paints fills and strokes; accentInk is the same hue used as ink —
    // as text it takes a deeper step, so a label sits above the 4.5:1 floor.
    readonly property color accent: "#90bcba"
    // Gilt: the ornament role (header rule and plaque edge) — the gold accent,
    // not the action accent.
    readonly property color gilt: "#d9d9c9"
    // Gilt as ink: the ornament tone is a stroke on paper, so gold read as text
    // takes the deeper step that clears 4.5:1 (the monitor's reset label).
    readonly property color giltInk: "#e7e5cf"
    readonly property color accentInk: "#b7d9d7"
    readonly property color accentText: "#232529"
    readonly property color danger: "#ccb8b8"
    readonly property color scrim: "#000000"

    // Material: hover lights the object instead of tinting it — one rung up the
    // tonal ladder (raisedHigh) plus a gilt hairline; press steps it back down to
    // base. hoverFillHigh is for an object whose resting fill is already
    // raisedHigh and has no rung left below it. Mint stays the action accent.
    readonly property color hoverFill: "#393c42"
    readonly property color hoverFillHigh: "#44474e"
    readonly property color pressFill: "#232529"

    // Cards: a plaque is a well and every block on it is a raised card, so the
    // grouping is elevation instead of a rule between sections. One fill, radius,
    // inset and gap everywhere; the card's own edge is the system hairline
    // (outline) because the tonal steps sit 1.14:1 apart and do not group alone.
    readonly property color cardFill: "#2e3035"
    readonly property int cardRadius: 8
    readonly property int cardPad: 16
    readonly property int cardGap: 12
    // Usage bars: a consumed fraction. One height and one track alpha everywhere,
    // so the bar in the battery panel and the bar in the AI plaque are one object.
    readonly property int usageBarHeight: 4
    readonly property real usageBarTrack: 0.14

    // Opacity
    readonly property real opacityMuted: 0.8
    readonly property real opacityDisabled: 0.55
    readonly property real opacityStateLayer: 0.09
    readonly property real opacityPlaceholder: 0.85
    readonly property real opacityCursor: 0.85
    readonly property real opacityFrame: 0.88

    // Typography: one UI face. JetBrainsMono Nerd Font is the only family this
    // desktop draws text with -- titles, values and body alike -- and Material
    // Symbols Rounded is the only icon face. The same family owns the terminal
    // and the code; a panel that mixes faces is the drift this replaces.
    readonly property string textFont: "JetBrainsMono Nerd Font"
    readonly property string uiFont: "JetBrainsMono Nerd Font"
    // Weight: 600 is asked for by name. The family is static, so font.weight is
    // what lands it: fontconfig resolves 600 to the real SemiBold face. The axis
    // map stays empty on purpose -- there is no wght axis here to apply.
    readonly property int fontWeightUi: 600
    readonly property var fontVariableAxesUi: ({})
    readonly property int fontWeightDisplay: 600
    readonly property var fontVariableAxesDisplay: ({})
    readonly property int fontWeightText: 600
    // Icon glyphs are a variable font too: same weight, plus the axes the
    // component inlines (FILL 0, GRAD 0, opsz 24).
    readonly property int fontWeightIcons: 600
    readonly property var fontVariableAxesIcons: ({ "FILL": 0, "wght": 600, "GRAD": 0, "opsz": 24 })
    readonly property string displayFont: "JetBrainsMono Nerd Font"
    readonly property string iconFont: "Material Symbols Rounded"
    readonly property real letterSpacingLabel: 1.4
    readonly property real letterSpacingCaption: 0.6
    readonly property real letterSpacingDisplay: 0

    // Shape
    readonly property int shapeSmall: 4
    readonly property int shapeMedium: 6
    readonly property int shapeLarge: 8
    readonly property int shapeExtraLarge: 12
    readonly property int shapeFull: 9999

    // Type: one ladder for every surface, read from theme/typography.json.
    // A panel picks a role; it never picks a size. The sizes are logical
    // pixels: the compositor scale is what makes them bigger on screen, so
    // text stays crisp and no multiplier belongs here.
    readonly property int fontSizeMicro: 11
    readonly property int fontSizeSmall: 12
    readonly property int fontSizeCaption: 13
    readonly property int fontSizeBody: 15
    readonly property int fontSizeTitle: 18
    readonly property int fontSizeDisplay: 24
    readonly property int iconSizeXs: 15
    readonly property int iconSizeSm: 19
    readonly property int iconSizeMd: 23
    readonly property int iconSizeLg: 29
    readonly property int iconSizeXl: 41
    readonly property int iconSizeTile: 49

    // Chrome and controls: one set of heights and steps for every surface,
    // read from theme/look.json. A panel picks a role; it never picks a number.
    readonly property int contentPad: 24
    readonly property int headerHeight: 30
    readonly property int footerHeight: 28
    readonly property int fieldHeight: 36
    readonly property int fieldHeightHero: 52
    readonly property int fieldHeightCompact: 32
    readonly property int buttonHeight: 32
    readonly property int buttonHeightLarge: 48
    readonly property int rowHeight: 46
    readonly property int contentPadTight: 20
    readonly property int footerHeightTall: 28
    readonly property int fieldHeightDense: 34
    readonly property int fieldHeightTall: 56
    readonly property int buttonHeightDense: 34
    readonly property int rowHeightTall: 48
    readonly property int iconButtonSize: 32
    readonly property int chipHeight: 28
    readonly property int cardHeight: 44
    readonly property int spacingTight: 6
    readonly property int headerHeightTall: 32
    readonly property int keycapHeight: 18
    readonly property int dotSize: 6
    readonly property int spacingXs: 4
    readonly property int spacingSmall: 8
    readonly property int spacingMedium: 12
    readonly property int spacingLarge: 16
    readonly property int spacingXl: 24
    readonly property int spacingXxl: 32
    readonly property int ruleWidth: 32
    readonly property int ruleThickness: 1
    readonly property int cursorWidth: 10
    readonly property int cursorHeight: 20
    readonly property int zBadge: 2
    readonly property int zOverlay: 20
    readonly property int zPopover: 99
    readonly property int zModal: 100
    readonly property real letterSpacingPassword: 10

    // Metrics
    readonly property int borderWidth: 1
    readonly property int hairline: 1

    // Panel geometry: every value comes from theme/look.json so the launcher
    // scales with the rest of the desktop instead of pinning its own numbers.
    readonly property int gridCell: 112
    readonly property int gridColumns: 6
    readonly property int panelMaxHeight: 560

    // Tile label block. The label is two lines of the small role and the tile
    // owns it: the label sits inside the item, not overflowing it. It used to be
    // anchored past the item's own height, so a two-line name (any app with more
    // than two words) painted into the row underneath. Measured once here so the
    // tile and the grid derive the same height from the same font.
    // QtObject has no default property, so the metrics are a bound property.
    readonly property FontMetrics labelMetrics: FontMetrics {
        font.family: root.uiFont
        font.pixelSize: root.fontSizeSmall
        font.weight: root.fontWeightUi
    }
    readonly property int launcherLabelLines: 2
    readonly property int launcherLabelHeight: Math.ceil(labelMetrics.height * launcherLabelLines)
    // Tile (gridCell - spacingSmall, inset by spacingXs top and bottom) plus the
    // label block below it.
    readonly property int launcherItemHeight: spacingXs * 2 + (gridCell - spacingSmall) + launcherLabelHeight
    // Pitch of one grid row: the item plus the air between the label and the next
    // row's tile.
    readonly property int launcherRowHeight: launcherItemHeight + spacingMedium
    // Derived so the grid always lands flush with the content padding.
    // +8px gutter for the thin vertical ScrollBar so it never paints over the 6th column.
    readonly property int panelWidth: gridColumns * gridCell + contentPad * 2 + 8

    // Scrim
    readonly property real scrimOpacity: 0.45

    // Motion: one subtle hover fade plus the plaque entrance, both timed from
    // theme/animations.json at generation time. Same two roles as every other
    // panel: the launcher used to read the JSON at run time and drift.
    readonly property int motionControlDuration: 110
    readonly property int motionControlEasing: Easing.OutCubic
    // Press steps the fill back down; shorter than hover so the click lands.
    readonly property int motionPressDuration: 80
    readonly property int motionEntranceDuration: 200
    readonly property int motionEntranceEasing: Easing.OutCubic
    readonly property int motionEntranceOffset: 8

    // Backdrop
    readonly property string backdropImage: "file://" + Quickshell.env("HOME") + "/.wallpapers/current/default-background"
}
