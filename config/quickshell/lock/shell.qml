import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The lock surface. One WlSessionLock, which asks the compositor to lock the
// session; the compositor then paints our surface on every output and swallows
// input until `unlock()` is answered by a successful PAM exchange.
//
// Reachable over IPC so a keybind can lock the session without a second process:
//   qs ipc -c lock call lock lock
ShellRoot {
    id: shell

    WlSessionLock {
        id: sessionLock

        // Never true at start: the surface exists so a lock can be requested, not
        // so the session locks itself when the bar restarts.
        locked: false

        surface: Component {
            WlSessionLockSurface {
                Lock {
                    anchors.fill: parent
                    // `unlock()` is not a method on this build of the type (it
                    // answered "Property 'unlock' is not a function", which is
                    // what left the session locked with no way out); clearing the
                    // `locked` property is what releases the compositor's lock.
                    onUnlocked: sessionLock.locked = false
                }
            }
        }
    }

    IpcHandler {
        target: "lock"

        function lock(): void {
            sessionLock.locked = true
        }

        function unlock(): void {
            sessionLock.locked = false
        }

        function status(): string {
            return sessionLock.locked ? "locked" : "unlocked"
        }
    }
}
