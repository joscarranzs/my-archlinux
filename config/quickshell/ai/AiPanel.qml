import QtQuick

// The AI panel as 04 · Panels draws it: a spend meter, not a chat. Two providers,
// one grid — the Nous wallet with its gauge at the top, the OpenCode allowance's
// three windows under a rule.
//
// Every y is the sheet's own, in theme/scale.json (ai block), because the frame
// is the build target and re-flowing it through containers would move lines the
// reviewer measures. The panel reads the JSON that scripts/session/tokens.py
// already produces; it formats, it does not fetch.
Item {
    id: panel

    property bool shown: false

    // tokens.py: {nous: {...}, go: {windows: [...], renews_at}, tokens: {...}}
    property var usage: ({})

    readonly property var a: Appearance
    readonly property var nous: usage.nous || ({})
    readonly property var go: usage.go || ({})
    readonly property var windows: go.windows || []

    readonly property bool nousOk: nous.ok === true && nous.balance_usd !== undefined
    readonly property bool nousStale: nous.stale === true
    readonly property bool goOk: go.ok === true

    readonly property real balance: nousOk ? nous.balance_usd : NaN
    readonly property real spent: nousOk ? nous.spent_usd : NaN
    readonly property real purchased: nousOk ? nous.purchased_usd : NaN
    readonly property real spentRatio: (isNaN(spent) || !(purchased > 0)) ? 0 : spent / purchased

    readonly property var rowLabels: ({ rolling: "5 h", weekly: "Weekly", monthly: "Monthly" })

    // The countdowns are read against a clock the panel owns, so a row updates
    // where it sits instead of waiting for the helper's next fetch.
    property real now: Date.now()

    Timer {
        interval: 60 * 1000
        repeat: true
        running: true
        triggeredOnStart: true
        onTriggered: panel.now = Date.now()
    }

    // Time left in a window, in the panel's own units ("5 h", "1 d 4 h").
    function remaining(iso) {
        if (!iso)
            return ""
        const ms = new Date(iso).getTime() - panel.now
        if (isNaN(ms) || ms <= 0)
            return "now"
        const minutes = Math.floor(ms / 60000)
        const days = Math.floor(minutes / 1440)
        const hours = Math.floor((minutes % 1440) / 60)
        if (days > 0)
            return days + " d " + hours + " h"
        if (hours > 0)
            return hours + " h " + (minutes % 60) + " m"
        return minutes + " m"
    }

    // A two-decimal amount, and an em dash where the provider did not answer: the
    // panel says what it does not know instead of showing a zero.
    function money(value) {
        return isNaN(value) ? "—" : "$" + value.toFixed(2)
    }

    function percent(value) {
        return value === undefined ? "—" : Math.round(value) + " %"
    }

    function renews(iso) {
        if (!iso)
            return ""
        const date = new Date(iso)
        return isNaN(date.getTime()) ? "" : "RENEWS " + Qt.formatDate(date, "d MMM").toUpperCase()
    }

    implicitWidth: a.aiWidth
    implicitHeight: a.aiHeight

    // ── the card ────────────────────────────────────────────────────────────
    Rectangle {
        anchors.fill: parent
        radius: a.radiusXl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: a.textInk
    }

    // ── header ──────────────────────────────────────────────────────────────
    Text {
        x: a.aiPad
        y: a.aiHeaderY
        text: "AI USAGE"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    // The mark sits on the content's right edge (the frame parks it 7 px inside,
    // which is its 19 px line box showing, not an inset).
    Text {
        x: panel.width - a.aiPad - a.barIcon
        y: a.aiHeaderY
        width: a.barIcon
        height: a.barIcon
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: "neurology"
        color: a.textInk
        font.family: a.fontIcons
        font.pixelSize: a.barIcon
        font.weight: Font.DemiBold
    }

    Rectangle {
        x: a.aiPad
        y: a.aiRuleY
        width: panel.width - 2 * a.aiPad
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    // ── the wallet ──────────────────────────────────────────────────────────
    Text {
        x: a.aiPad
        y: a.aiNousY
        text: panel.nousStale ? "NOUS PORTAL · STALE" : "NOUS PORTAL"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    Text {
        id: amount
        x: a.aiPad
        y: a.aiAmountY
        text: panel.money(panel.balance)
        color: a.textInk
        font.family: a.fontSans
        font.pixelSize: a.sizeAmount
        font.weight: Font.Medium
    }

    // On the amount's baseline: a 32 px number under a 11 px word makes the
    // optical centre of the pair the digit's waist, and the baseline is where the
    // two agree without a magic offset.
    Text {
        x: amount.x + amount.width + a.spaceTight
        y: amount.y + amount.baselineOffset - baselineOffset
        text: "CREDIT"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: a.trackingHint
    }

    // ── the gauge ───────────────────────────────────────────────────────────
    // The sheet draws an outlined pill and sets the fill inside it, 5 px in, so
    // the fill never touches the stroke.
    Rectangle {
        x: a.aiPad
        y: a.aiGaugeY
        width: panel.width - 2 * a.aiPad
        height: a.aiGaugeHeight
        radius: a.radiusFull
        color: "transparent"
        border.width: a.hairline
        border.color: a.textInk

        Rectangle {
            x: a.aiGaugeInset
            y: a.aiGaugeInset
            width: Math.max(0, (parent.width - 2 * a.aiGaugeInset) * panel.spentRatio)
            height: parent.height - 2 * a.aiGaugeInset
            radius: a.radiusFull
            color: a.textInk
        }
    }

    Text {
        x: a.aiPad
        y: a.aiSpentY
        text: "Spent"
        color: a.textInk
        font.family: a.fontSans
        font.pixelSize: a.sizeRow
    }

    Text {
        x: a.aiPad
        y: a.aiSpentY
        width: panel.width - 2 * a.aiPad
        horizontalAlignment: Text.AlignRight
        text: panel.money(panel.spent) + " · " + Math.round(panel.spentRatio * 100) + " %"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeRow
    }

    Rectangle {
        x: a.aiPad
        y: a.aiRule2Y
        width: panel.width - 2 * a.aiPad
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    // ── the allowance ───────────────────────────────────────────────────────
    Text {
        x: a.aiPad
        y: a.aiGoY
        text: "OPENCODE"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    Text {
        x: a.aiPad
        y: a.aiGoY
        width: panel.width - 2 * a.aiPad
        horizontalAlignment: Text.AlignRight
        text: panel.renews(panel.go.renews_at)
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    Repeater {
        model: panel.windows

        Item {
            required property var modelData
            required property int index

            // The row spans the card: without a width the right-anchored
            // countdown hangs off the negative edge and nothing is drawn.
            width: panel.width
            y: a.aiRowY + index * a.aiRowPitch

            Text {
                x: a.aiPad
                text: panel.rowLabels[modelData.key] || modelData.key
                color: a.textInk
                font.family: a.fontSans
                font.pixelSize: a.sizeRow
            }

            // Percentage first, the time the window has left second: the number
            // that resets leads, the date that explains it follows.
            Row {
                anchors.right: parent.right
                anchors.rightMargin: a.aiPad
                spacing: a.spaceTight

                Text {
                    text: panel.percent(modelData.percent)
                    color: a.textInk
                    font.family: a.fontSans
                    font.pixelSize: a.sizeRow
                }

                Text {
                    text: "·"
                    color: a.textMuted
                    font.family: a.fontSans
                    font.pixelSize: a.sizeRow
                }

                Text {
                    text: panel.remaining(modelData.resets_at)
                    color: a.textMuted
                    font.family: a.fontSans
                    font.pixelSize: a.sizeRow
                }
            }

            Rectangle {
                x: a.aiPad
                y: a.aiRowRule
                width: panel.width - 2 * a.aiPad
                height: a.hairline
                color: a.surfaceRaisedHigh
            }
        }
    }
}
