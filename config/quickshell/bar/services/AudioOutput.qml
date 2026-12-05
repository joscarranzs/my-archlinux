pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Services.Pipewire

// The default audio output, read and written through Quickshell's PipeWire
// service. The value is live: no wpctl process per tick, and no risk of the
// panel showing a number that the mixer already moved on from.
//
// DUPLICATED ON PURPOSE in bar/services/ and volume/services/. Quickshell does
// not register a symlinked singleton in a directory's synthetic qmldir — the
// link loads as "AudioOutput is not defined" and the surface silently keeps
// drawing with the property undefined. So both copies are real files: change
// one, copy it over the other, or the bar glyph and the panel will disagree.
//
// `available` guards every read because the node arrives asynchronously and the
// bindings evaluate before PipeWire has answered.
Singleton {
    id: root

    readonly property var sink: Pipewire.defaultAudioSink
    readonly property bool available: sink != null && sink.audio != null

    // PipeWire can report a non-finite volume for a node whose channel map is
    // not settled (or whose channels vanished while the node is still alive).
    // A NaN escaping here prints "NaN%" and matches no glyph band, so the panel
    // would show a speaker with waves over a reading of nothing.
    readonly property real volume: {
        if (!available) return 0;
        const raw = sink.audio.volume;
        return isFinite(raw) ? Math.max(0, Math.min(1, raw)) : 0;
    }
    readonly property bool muted: available ? sink.audio.muted === true : false
    readonly property int percent: Math.round(root.volume * 100)

    readonly property string deviceName: {
        if (!available) return "No output";
        return sink.description && sink.description.length > 0
            ? sink.description
            : sink.name;
    }

    // The glyph follows the level, not just mute: a bar that always shows
    // "volume_up" while the mixer sits at 20 % is the same lie as a hardcoded
    // workspace index. Three states that used to look alike are kept apart:
    // no sink at all is "no_sound" (an X, not the muted speaker), mute is
    // "volume_off", and silence by level is still "volume_off" because the sink
    // is, in fact, producing nothing.
    readonly property string glyph: {
        if (!root.available) return "no_sound";
        if (root.muted || root.volume <= 0.001) return "volume_off";
        return root.volume < 0.34 ? "volume_mute"
            : (root.volume < 0.67 ? "volume_down" : "volume_up");
    }

    // Keeps the node subscribed. Without it the properties exist but never update,
    // so the panel would show whatever it read at start-up. An empty list while
    // there is no sink: handing null to the tracker is a type error waiting for
    // the next Quickshell release.
    property PwObjectTracker tracker: PwObjectTracker {
        objects: root.sink ? [root.sink] : []
    }

    function setVolume(value) {
        if (!available) return;
        sink.audio.volume = Math.max(0, Math.min(1, value));
    }

    function adjust(delta) {
        root.setVolume(root.volume + delta);
    }

    function toggleMute() {
        if (!available) return;
        sink.audio.muted = !sink.audio.muted;
    }
}
