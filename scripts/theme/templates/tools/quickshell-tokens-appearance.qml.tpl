import QtQuick
import Quickshell
import Quickshell.Io

// Design tokens for the token/credit panel (MD3 roles mapped to the {{palette.name}}
// palette). Generated from theme/colors.json + theme/look.json +
// theme/typography.json. Colour, type and shape roles are shared with the
// launcher and the lock surface so every Quickshell surface stays one family;
// chrome metrics (padding, header, rule) come from look.launcher on
// purpose, and only the readout geometry is the panel's own block. Names avoid
// the `on*` prefix reserved by QML.
QtObject {
    id: root
    // Color roles
    readonly property color surface: "{{surface.base}}"
    readonly property color surfaceContainer: "{{surface.raised}}"
    readonly property color surfaceContainerHigh: "{{surface.raisedHigh}}"
    readonly property color outline: "{{surface.line}}"
    readonly property color text: "{{text.ink}}"
    readonly property color textFaint: "{{text.inkFaint}}"
    readonly property color textMuted: "{{text.inkSoft}}"
    // accent paints fills and strokes; accentInk is the same hue used as ink —
    // as text it takes a deeper step, so a label sits above the 4.5:1 floor.
    readonly property color accent: "{{accent.primary}}"
    // Gilt: the ornament role (header rule and plaque edge) — the gold accent,
    // not the action accent.
    readonly property color gilt: "{{accent.tertiary}}"
    // Gilt as ink: the ornament tone is a stroke on paper, so gold read as text
    // takes the deeper step that clears 4.5:1 (the monitor's reset label).
    readonly property color giltInk: "{{accent.tertiaryInk}}"
    readonly property color accentInk: "{{accent.primaryInk}}"
    readonly property color danger: "{{signal.red}}"
    readonly property color scrim: "#000000"

    // Material: hover lights the object instead of tinting it — one rung up the
    // tonal ladder (raisedHigh) plus a gilt hairline; press steps it back down to
    // base. hoverFillHigh is for an object whose resting fill is already
    // raisedHigh and has no rung left below it. Mint stays the action accent.
    readonly property color hoverFill: "{{surface.raisedHigh}}"
    readonly property color hoverFillHigh: "{{surface.selection}}"
    readonly property color pressFill: "{{surface.base}}"

    // Cards: a plaque is a well and every block on it is a raised card, so the
    // grouping is elevation instead of a rule between sections. One fill, radius,
    // inset and gap everywhere; the card's own edge is the system hairline
    // (outline) because the tonal steps sit 1.14:1 apart and do not group alone.
    readonly property color cardFill: "{{surface.raised}}"
    readonly property int cardRadius: {{look.borders.radius.lg}}
    readonly property int cardPad: {{look.spacing.lg}}
    readonly property int cardGap: {{look.spacing.md}}
    // Usage bars: a consumed fraction. One height and one track alpha everywhere,
    // so the bar in the battery panel and the bar in the AI plaque are one object.
    readonly property int usageBarHeight: {{look.spacing.xs}}
    readonly property real usageBarTrack: {{look.opacity.barTrack}}

    // Opacity
    readonly property real opacityMuted: {{look.opacity.muted}}
    readonly property real opacityDim: {{look.opacity.dim}}
    readonly property real opacityFrame: {{look.opacity.frame}}
    readonly property real opacityStateLayer: {{look.opacity.stateLayer}}
    readonly property real opacityPlaceholder: {{look.opacity.placeholder}}
    readonly property real opacityDisabled: {{look.opacity.disabled}}

    // Typography: one UI face. JetBrainsMono Nerd Font is the only family this
    // desktop draws text with -- titles, values and body alike -- and Material
    // Symbols Rounded is the only icon face. The same family owns the terminal
    // and the code; a panel that mixes faces is the drift this replaces.
    readonly property string textFont: "{{typography.fonts.ui}}"
    readonly property string uiFont: "{{typography.fonts.ui}}"
    // Weight: 600 is asked for by name. The family is static, so font.weight is
    // what lands it: fontconfig resolves 600 to the real SemiBold face. The axis
    // map stays empty on purpose -- there is no wght axis here to apply.
    readonly property int fontWeightUi: {{typography.weights.ui}}
    readonly property var fontVariableAxesUi: ({})
    readonly property int fontWeightDisplay: {{typography.weights.display}}
    readonly property var fontVariableAxesDisplay: ({})
    readonly property int fontWeightText: {{typography.weights.text}}
    // Icon glyphs are a variable font too: same weight, plus the axes the
    // component inlines (FILL 0, GRAD 0, opsz 24).
    readonly property int fontWeightIcons: {{typography.weights.icons}}
    readonly property var fontVariableAxesIcons: ({ "FILL": 0, "wght": {{typography.weights.icons}}, "GRAD": 0, "opsz": 24 })
    readonly property string displayFont: "{{typography.fonts.ui}}"
    readonly property string iconFont: "{{typography.fonts.icons}}"
    readonly property real letterSpacingLabel: {{typography.letterSpacing.label}}
    readonly property real letterSpacingCaption: {{typography.letterSpacing.caption}}
    readonly property real letterSpacingDisplay: {{typography.letterSpacing.display}}
    // Type: one ladder for every surface, read from theme/typography.json.
    // A panel picks a role; it never picks a size. The sizes are logical
    // pixels: the compositor scale is what makes them bigger on screen, so
    // text stays crisp and no multiplier belongs here.
    readonly property int fontSizeMicro: {{typography.sizes.micro}}
    readonly property int fontSizeSmall: {{typography.sizes.small}}
    readonly property int fontSizeCaption: {{typography.sizes.caption}}
    readonly property int fontSizeBody: {{typography.sizes.body}}
    readonly property int fontSizeTitle: {{typography.sizes.title}}
    readonly property int fontSizeDisplay: {{typography.sizes.display}}
    readonly property int iconSizeXs: {{typography.sizes.iconXs}}
    readonly property int iconSizeSm: {{typography.sizes.iconSm}}
    readonly property int iconSizeMd: {{typography.sizes.iconMd}}
    readonly property int iconSizeLg: {{typography.sizes.iconLg}}
    readonly property int iconSizeXl: {{typography.sizes.iconXl}}
    readonly property int iconSizeTile: {{typography.sizes.iconTile}}

    // Chrome and controls: one set of heights and steps for every surface,
    // read from theme/look.json. A panel picks a role; it never picks a number.
    readonly property int contentPad: {{look.controls.contentPad}}
    readonly property int headerHeight: {{look.controls.headerHeight}}
    readonly property int footerHeight: {{look.controls.footerHeightTall}}
    readonly property int fieldHeight: {{look.controls.fieldHeight}}
    readonly property int fieldHeightHero: {{look.controls.fieldHeightHero}}
    readonly property int fieldHeightCompact: {{look.controls.fieldHeightCompact}}
    readonly property int buttonHeight: {{look.controls.buttonHeight}}
    readonly property int buttonHeightLarge: {{look.controls.buttonHeightLarge}}
    readonly property int rowHeight: {{look.controls.rowHeight}}
    readonly property int contentPadTight: {{look.controls.contentPadTight}}
    readonly property int footerHeightTall: {{look.controls.footerHeightTall}}
    readonly property int fieldHeightDense: {{look.controls.fieldHeightDense}}
    readonly property int fieldHeightTall: {{look.controls.fieldHeightTall}}
    readonly property int buttonHeightDense: {{look.controls.buttonHeightDense}}
    readonly property int rowHeightTall: {{look.controls.rowHeightTall}}
    readonly property int iconButtonSize: {{look.controls.iconButtonSize}}
    readonly property int chipHeight: {{look.controls.chipHeight}}
    readonly property int cardHeight: {{look.controls.cardHeight}}
    readonly property int spacingTight: {{look.spacing.tight}}
    readonly property int headerHeightTall: {{look.controls.headerHeightTall}}
    readonly property int keycapHeight: {{look.controls.keycapHeight}}
    readonly property int dotSize: {{look.controls.dotSize}}
    readonly property int spacingXs: {{look.spacing.xs}}
    readonly property int spacingSmall: {{look.spacing.sm}}
    readonly property int spacingMedium: {{look.spacing.md}}
    readonly property int spacingLarge: {{look.spacing.lg}}
    readonly property int spacingXl: {{look.spacing.xl}}
    readonly property int spacingXxl: {{look.spacing.xxl}}
    readonly property int ruleWidth: {{look.controls.ruleWidth}}
    readonly property int ruleThickness: {{look.controls.ruleThickness}}
    readonly property int cursorWidth: {{look.controls.cursorWidth}}
    readonly property int cursorHeight: {{look.controls.cursorHeight}}
    readonly property int zBadge: {{look.controls.zBadge}}
    readonly property int zOverlay: {{look.controls.zOverlay}}
    readonly property int zPopover: {{look.controls.zPopover}}
    readonly property int zModal: {{look.controls.zModal}}
    readonly property real letterSpacingPassword: {{typography.letterSpacing.password}}

    // Shape
    readonly property int shapeSmall: {{look.borders.radius.sm}}
    readonly property int shapeMedium: {{look.borders.radius.md}}
    readonly property int shapeLarge: {{look.borders.radius.lg}}
    readonly property int shapeExtraLarge: {{look.borders.radius.xl}}
    readonly property int shapeFull: {{look.borders.radius.full}}


    // Metrics
    readonly property int borderWidth: {{look.borders.width}}
    readonly property int hairline: {{look.metrics.hairline}}


    // Readout geometry. One column per metric, so the numbers line up down the
    // panel instead of drifting with their own glyph widths.
    readonly property int tokensWidth: {{look.tokens.width}}
    readonly property int tokensSectionGap: {{look.spacing.md}}
    readonly property int tokensRowGap: {{look.controls.readoutRowGap}}
    readonly property int tokensMetricGap: {{look.tokens.metricGap}}
    readonly property int tokensLabelWidth: {{look.tokens.labelWidth}}
    readonly property int tokensPercentWidth: {{look.tokens.percentWidth}}
    // Two fixed columns of the readout: the countdown to a reset, and the
    // used / max pair of the context row. Fixed so the bars beside them all start
    // and end on the same two verticals.
    readonly property int tokensResetWidth: {{look.tokens.resetWidth}}
    readonly property int tokensContextWidth: {{look.tokens.contextWidth}}
    // Warning thresholds: the panel turns the bar gold near the limit and red at
    // it. Numbers, not copy, so the notification and the colour agree.
    readonly property real tokensAlertThreshold: {{look.tokens.alertThreshold}}
    readonly property real tokensCriticalThreshold: {{look.tokens.criticalThreshold}}

    // Motion: only the state layer of a clickable row fades, same duration the
    // launcher uses for its tiles.
    readonly property int motionControlDuration: {{animations.ui.controlDuration}}
    readonly property int motionControlEasing: {{animations.ui.controlEasing}}
    readonly property int motionEntranceDuration: {{animations.ui.entranceDuration}}
    readonly property int motionEntranceEasing: {{animations.ui.entranceEasing}}
    readonly property int motionEntranceOffset: {{animations.ui.entranceOffset}}

    // Scrim
    readonly property real scrimOpacity: {{look.opacity.scrim}}
}
