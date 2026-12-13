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
    readonly property int lockGlyph: 17
    readonly property int lockFrameWidth: 1440
    readonly property int lockFrameHeight: 810
    readonly property int lockCursorHeight: 20
    readonly property int lockEyeInset: 16
    readonly property int lockTargetInset: 8
    readonly property int lockTargetWidth: 38

    // Bar metrics
    readonly property int barHeight: 28
    readonly property int barLogoSection: 60
    readonly property int barLogo: 16
    readonly property int barWorkspaces: 5
    readonly property int barWorkspaceSection: 200
    readonly property int barWorkspaceCell: 32
    readonly property int barWorkspaceBlock: 20
    readonly property int barIcon: 15
    readonly property int barIconBattery: 17
    readonly property int barTraySection: 280
    readonly property int barTrayGap: 18
    readonly property int barWifiWeakSignal: 40

    // Calendar metrics
    readonly property int calendarWidth: 312
    readonly property int calendarPad: 24
    readonly property int calendarHeaderHeight: 19
    readonly property int calendarHeaderGap: 13
    readonly property int calendarWeekdayHeight: 12
    readonly property int calendarGridGap: 10
    readonly property int calendarCell: 36
    readonly property int calendarCellGap: 2
    readonly property int calendarIcon: 15
    readonly property int calendarColumns: 7
    readonly property int calendarMinRows: 5

    // Panel metrics
    readonly property int panelSlack: 1
    readonly property int panelFocusRetryMs: 24
    readonly property int panelFocusTries: 10

    // Launcher metrics
    readonly property int launcherWidth: 728
    readonly property int launcherHeight: 400
    readonly property int launcherIcon: 41
    readonly property int launcherFieldHeight: 18
    readonly property int launcherFieldReserve: 48
    readonly property int launcherKeyGap: 18
    readonly property int launcherKeyPadX: 20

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
    readonly property int volumeGlyph: 15
    readonly property int volumeLowLevel: 50
    readonly property int volumeSendMs: 80

    // OSD metrics
    readonly property int osdWidth: 340
    readonly property int osdHeight: 64
    readonly property int osdPad: 20
    readonly property int osdGlyph: 20
    readonly property int osdGlyphGap: 14
    readonly property int osdTrackWidth: 216
    readonly property int osdTrackHeight: 6
    readonly property int osdStep: 5
    readonly property int osdHideMs: 1600

    // AI panel metrics
    readonly property int aiWidth: 312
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
    readonly property int brightnessGlyph: 15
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
    readonly property int wifiGlyph: 15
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

    // Monitor metrics
    readonly property int monitorWidth: 312
    readonly property int monitorPad: 24
    readonly property int monitorHeaderHeight: 16
    readonly property int monitorRuleGap: 15
    readonly property int monitorRowsGap: 8
    readonly property int monitorRowHeight: 42
    readonly property int monitorRowGap: 2
    readonly property int monitorRowPad: 10
    readonly property int monitorTextX: 36
    readonly property int monitorGlyph: 15
    readonly property int monitorCheckInset: 18
    readonly property int monitorMaxRows: 3
    readonly property int monitorLabelGap: 16
    readonly property int monitorLabelHeight: 16
    readonly property int monitorSegGap: 8
    readonly property int monitorSegHeight: 44
    readonly property int monitorSegPad: 7
    readonly property int monitorSegItemHeight: 30
    readonly property int monitorSegItemGap: 6
    readonly property var monitorSteps: [1, 1.25, 1.5, 1.6667, 2]

    // Battery metrics
    readonly property int batteryWidth: 312
    readonly property int batteryPad: 24
    readonly property int batteryHeaderHeight: 16
    readonly property int batteryRuleGap: 16
    readonly property int batteryGlyph: 15
    readonly property int batteryLevelGap: 11
    readonly property int batteryLevelHeight: 38
    readonly property int batteryMarkGap: 4
    readonly property int batteryTrackGap: 12
    readonly property int batteryTrackHeight: 26
    readonly property int batteryTrackInset: 5
    readonly property int batteryLabelGap: 14
    readonly property int batteryLabelHeight: 16
    readonly property int batteryOptionGap: 14
    readonly property int batteryOptionHeight: 15
    readonly property int batteryOptionPitch: 88
    readonly property int batteryUnderlineGap: 19
    readonly property int batteryUnderlineHeight: 2
    readonly property int batteryRowGap: 38
    readonly property int batteryRowPitch: 36
    readonly property int batteryRowRule: 26
    readonly property int batteryRowHeight: 17
    readonly property int batteryPadBottom: 23

    // Session and power metrics
    readonly property int powerWidth: 320
    readonly property int powerPad: 24
    readonly property int powerHeaderHeight: 16
    readonly property int powerRuleGap: 16
    readonly property int powerRowsGap: 8
    readonly property int powerGlyph: 15
    readonly property int powerTextGap: 10
    readonly property int powerRowHeight: 42
    readonly property int powerRowPitch: 44
    readonly property int powerRowPad: 10
    readonly property int powerGroupRuleGap: 13
    readonly property int powerGroupGap: 8
    readonly property int powerFooterRuleGap: 13
    readonly property int powerKeyHeight: 22
    readonly property int powerKeyPad: 10
    readonly property int powerKeyGap: 8
    readonly property int powerLegendGap: 16
    readonly property int powerFooterGap: 11
    readonly property int powerPadBottom: 14

    // Icons: measured optical factor per glyph (equal inked area)
    readonly property var iconOptics: {"battery_alert": 1.0, "battery_android_0": 1.117, "battery_android_1": 1.117, "battery_android_2": 1.117, "battery_android_3": 1.117, "battery_android_4": 1.117, "battery_android_5": 1.117, "battery_android_6": 1.117, "battery_android_bolt": 1.135, "battery_android_full": 1.117, "battery_unknown": 1.167, "bedtime": 0.966, "brightness_6": 0.896, "check": 1.0, "chevron_left": 1.0, "chevron_right": 1.0, "keyboard_arrow_down": 1.0, "lock": 1.006, "logout": 1.034, "monitor": 0.97, "neurology": 1.002, "power_settings_new": 0.927, "public": 0.921, "restart_alt": 1.074, "signal_wifi_0_bar": 1.0, "signal_wifi_1_bar": 1.0, "signal_wifi_2_bar": 1.0, "signal_wifi_bad": 0.989, "visibility": 1.031, "visibility_off": 0.932, "volume_down": 1.0, "volume_off": 0.963, "volume_up": 1.07, "wifi": 0.987, "wifi_find": 0.98, "wifi_off": 0.933}

    // Type
    readonly property string fontSans: "Inter"
    readonly property string fontMono: "JetBrainsMono Nerd Font"
    readonly property string fontIcons: "Material Symbols Rounded"
    readonly property real displayScale: 1.5
    readonly property real fontScale: 0.922
    readonly property int sizeTerminal: 9
    readonly property int sizeOverline: 9
    readonly property int sizeHint: 9
    readonly property int sizeMicro: 10
    readonly property int sizeLabel: 10
    readonly property int sizeSmall: 11
    readonly property int sizeCaption: 12
    readonly property int sizeRow: 13
    readonly property int sizeBody: 14
    readonly property int sizeTitle: 17
    readonly property int sizeHeadline: 18
    readonly property int sizeDisplay: 22
    readonly property int sizeHero: 28
    readonly property int sizeAmount: 30
    readonly property int sizeClock: 66
    readonly property int sizeMasthead: 192
    readonly property int lockClockSize: 184
    readonly property int lockInitialsSize: 24
    readonly property int lockNameSize: 16
    readonly property int barClockSize: 13
    readonly property int barWorkspaceSize: 9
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
