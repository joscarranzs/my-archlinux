// Generated from theme/palette.json, scale.json, motion.json and typography.json
// by scripts/theme/apply.py (Ocaso · dark) - do not edit.
// The one place a surface reads a colour, a stroke, a radius, a spacing step or a
// type size from. A surface that writes its own literal is drift.
// Same directory as shell.qml: read Appearance.<role>.
pragma Singleton

import QtQuick

QtObject {
    // The palette's own name: a wordmark that is typed by hand drifts the
    // moment the theme is renamed.
    readonly property string name: "Ocaso"

    // Colour roles
    readonly property color surface: "#131515"
    readonly property color surfaceRaised: "#222222"
    readonly property color surfaceRaisedHigh: "#32302E"
    readonly property color surfaceHover: "#222220"
    readonly property color surfacePressed: "#2E2D29"
    readonly property color surfaceLine: "#1D1F1E"
    readonly property color surfaceBorder: "#1D1F1E"
    readonly property color surfaceSelection: "#282725"
    readonly property color textInk: "#F1E4C2"
    readonly property color textBright: "#F7F0DD"
    readonly property color textSoft: "#E5D5B1"
    readonly property color textMuted: "#A89984"
    readonly property color textFaint: "#655E52"
    readonly property color accent: "#F1E4C2"
    readonly property color accentInk: "#E5D5B1"
    readonly property color inkOnAccent: "#131515"
    readonly property color danger: "#F16E65"
    readonly property color warning: "#EFBE71"
    readonly property color success: "#B6C36F"
    readonly property color info: "#8ECD84"
    readonly property color focus: "#A89984"

    // Stroke
    readonly property int hairline: 1
    readonly property int border: 2

    // Radius
    readonly property int radiusNone: 0
    readonly property int radiusXs: 2
    readonly property int radiusSm: 4
    readonly property int radiusMd: 6
    readonly property int radiusLg: 8
    readonly property int radiusXl: 12
    readonly property int radiusXxl: 16
    readonly property int radiusFull: 9999

    // Spacing
    readonly property int spaceTight: 6
    readonly property int spaceXs: 4
    readonly property int spaceSm: 8
    readonly property int spaceMd: 12
    readonly property int spaceLg: 16
    readonly property int spaceXl: 24
    readonly property int spaceXxl: 32

    // Lock screen metrics
    readonly property int lockAvatar: 88
    readonly property int lockFieldWidth: 340
    readonly property int lockFieldHeight: 54
    readonly property int lockInset: 56
    readonly property int lockGlyph: 18

    // Bar metrics
    readonly property int barHeight: 28
    readonly property int barLogoSection: 60
    readonly property int barLogo: 16
    readonly property int barWorkspaces: 5
    readonly property int barWorkspaceSection: 200
    readonly property int barWorkspaceCell: 32
    readonly property int barWorkspaceBlock: 20
    readonly property int barIcon: 16
    readonly property int barIconBattery: 18
    readonly property int barTraySection: 280
    readonly property int barTrayGap: 18

    // Calendar metrics
    readonly property int calendarWidth: 312
    readonly property int calendarPad: 24
    readonly property int calendarHeaderHeight: 19
    readonly property int calendarHeaderGap: 13
    readonly property int calendarWeekdayHeight: 12
    readonly property int calendarGridGap: 10
    readonly property int calendarCell: 36
    readonly property int calendarCellGap: 2
    readonly property int calendarIcon: 16
    readonly property int calendarColumns: 7
    readonly property int calendarMinRows: 5

    // Panel metrics
    readonly property int panelSlack: 1
    readonly property int panelFocusRetryMs: 24
    readonly property int panelFocusTries: 10

    // Launcher metrics
    readonly property int launcherWidth: 728
    readonly property int launcherHeight: 400

    // Volume metrics
    readonly property int volumeWidth: 312
    readonly property int volumePad: 24
    readonly property int volumeHeaderHeight: 16
    readonly property int volumeHeaderGap: 20
    readonly property int volumeTrackHeight: 3
    readonly property int volumeKnob: 16
    readonly property int volumeRuleGap: 17
    readonly property int volumeRowsGap: 8
    readonly property int volumeRowHeight: 42
    readonly property int volumeRowGap: 2
    readonly property int volumeRowPad: 10
    readonly property int volumeGlyph: 16
    readonly property int volumeLowLevel: 50
    readonly property int volumeSendMs: 80

    // OSD metrics
    readonly property int osdWidth: 340
    readonly property int osdHeight: 64
    readonly property int osdPad: 20
    readonly property int osdGlyph: 22
    readonly property int osdGlyphGap: 14
    readonly property int osdTrackWidth: 216
    readonly property int osdTrackHeight: 6
    readonly property int osdStep: 5
    readonly property int osdHideMs: 1600

    // AI panel metrics
    readonly property int aiWidth: 340
    readonly property int aiHeight: 376
    readonly property int aiPad: 24
    readonly property int aiHeaderY: 24
    readonly property int aiRuleY: 56
    readonly property int aiNousY: 70
    readonly property int aiAmountY: 92
    readonly property int aiGaugeY: 138
    readonly property int aiGaugeHeight: 26
    readonly property int aiGaugeInset: 5
    readonly property int aiSpentY: 181
    readonly property int aiRule2Y: 207
    readonly property int aiGoY: 223
    readonly property int aiRowY: 254
    readonly property int aiRowPitch: 36
    readonly property int aiRowRule: 26

    // Brightness metrics
    readonly property int brightnessWidth: 312
    readonly property int brightnessPad: 24
    readonly property int brightnessHeaderHeight: 16
    readonly property int brightnessHeaderGap: 20
    readonly property int brightnessTrackHeight: 3
    readonly property int brightnessKnob: 16
    readonly property int brightnessRuleGap: 17
    readonly property int brightnessRowsGap: 8
    readonly property int brightnessRowHeight: 42
    readonly property int brightnessRowGap: 2
    readonly property int brightnessRowPad: 10
    readonly property int brightnessGlyph: 16
    readonly property int brightnessMin: 5
    readonly property int brightnessStep: 5
    readonly property int brightnessSendMs: 80

    // WiFi metrics
    readonly property int wifiWidth: 312
    readonly property int wifiPad: 24
    readonly property int wifiHeaderHeight: 16
    readonly property int wifiRuleGap: 15
    readonly property int wifiRowsGap: 8
    readonly property int wifiRowHeight: 42
    readonly property int wifiRowGap: 2
    readonly property int wifiRowPad: 10
    readonly property int wifiTextX: 36
    readonly property int wifiGlyph: 16
    readonly property int wifiBarWidth: 2
    readonly property int wifiBarGap: 2
    readonly property var wifiBarHeights: [4, 7, 10, 13]
    readonly property int wifiCheckInset: 42
    readonly property int wifiLockInset: 18
    readonly property int wifiMaxRows: 5
    readonly property int wifiTitleY: 23
    readonly property int wifiTitleX: 47
    readonly property int wifiLabelY: 67
    readonly property int wifiInputY: 91
    readonly property int wifiInputHeight: 42
    readonly property int wifiFieldPad: 16
    readonly property int wifiButtonWidth: 103
    readonly property int wifiButtonHeight: 35
    readonly property int wifiButtonTextPad: 20
    readonly property int wifiMessageY: 139
    readonly property int wifiButtonY: 149
    readonly property int wifiErrorButtonY: 168
    readonly property int wifiStatusX: 57
    readonly property int wifiSpinner: 22
    readonly property int wifiProgressY: 193
    readonly property int wifiProgressHeight: 4
    readonly property int wifiSegment: 84
    readonly property int wifiSpinMs: 900
    readonly property int wifiSweepMs: 1400
    readonly property int wifiPollMs: 2000
    readonly property int wifiConnectWait: 25

    // Bluetooth metrics
    readonly property int bluetoothWidth: 312
    readonly property int bluetoothPad: 24
    readonly property int bluetoothHeaderHeight: 16
    readonly property int bluetoothRuleGap: 15
    readonly property int bluetoothRowsGap: 8
    readonly property int bluetoothRowHeight: 42
    readonly property int bluetoothRowGap: 2
    readonly property int bluetoothRowPad: 10
    readonly property int bluetoothTextX: 36
    readonly property int bluetoothGlyph: 16
    readonly property int bluetoothCheckInset: 18
    readonly property int bluetoothMaxRows: 5
    readonly property int bluetoothToastWidth: 312
    readonly property int bluetoothToastHeight: 78
    readonly property int bluetoothToastDot: 8
    readonly property int bluetoothToastDotX: 19
    readonly property int bluetoothToastDotY: 21
    readonly property int bluetoothToastTextX: 39
    readonly property int bluetoothToastTitleY: 15
    readonly property int bluetoothToastTitleSize: 14
    readonly property int bluetoothToastSubY: 37
    readonly property int bluetoothToastActionY: 29
    readonly property int bluetoothToastMs: 4000
    readonly property int bluetoothAttemptMs: 12000
    readonly property int bluetoothAttemptPollMs: 300

    // Type
    readonly property string fontSans: "Inter"
    readonly property string fontMono: "JetBrainsMono Nerd Font"
    readonly property string fontIcons: "Material Symbols Rounded"
    readonly property int sizeTerminal: 10
    readonly property int sizeOverline: 9
    readonly property int sizeHint: 10
    readonly property int sizeMicro: 11
    readonly property int sizeLabel: 11
    readonly property int sizeSmall: 12
    readonly property int sizeCaption: 13
    readonly property int sizeRow: 14
    readonly property int sizeBody: 15
    readonly property int sizeTitle: 18
    readonly property int sizeHeadline: 20
    readonly property int sizeDisplay: 24
    readonly property int sizeHero: 30
    readonly property int sizeAmount: 32
    readonly property int sizeClock: 72
    readonly property int sizeMasthead: 208
    readonly property int lockClockSize: 200
    readonly property int lockInitialsSize: 26
    readonly property int lockNameSize: 17
    readonly property int barClockSize: 14
    readonly property int barWorkspaceSize: 10
    readonly property int barLabelSize: 9
    readonly property real trackingValue: 0.6
    readonly property real trackingHint: 0.8
    readonly property real trackingTag: 1.2
    readonly property real trackingLabel: 1.4
    readonly property real trackingWide: 1.8
    readonly property real trackingWidest: 2.4
    readonly property real trackingMasthead: -11

    // Motion curves (cubic-bezier control points)
    readonly property var curveStandard: [0.2, 0.0, 0.0, 1.0]
    readonly property var curveDecel: [0.05, 0.7, 0.1, 1.0]
    readonly property var curveAccel: [0.3, 0.0, 0.8, 0.15]

    // Motion (ms, the same leaves the compositor animates)
    readonly property int motionFast: 120
    readonly property int motionBase: 200
    readonly property int motionSlow: 280
}
