#!/usr/bin/env bash
# Controlled lock test: lock, capture, type a wrong password, capture, unlock —
# and always unlock, even if a step fails. The agent keeps working while the
# session is locked, so the IPC unlock is the way out; nothing here depends on
# the locked surface being usable.
set -uo pipefail

OUT="${1:-/tmp/locktest}"
IPC=(qs ipc -c lock call lock)

"${IPC[@]}" lock >/dev/null 2>&1 || { echo "could not request the lock"; exit 1; }
sleep 2
grim "${OUT}-locked.png" 2>/dev/null

# A deliberately wrong password: this exercises PAM without knowing the real one.
wtype "definitely-wrong-password" 2>/dev/null
sleep 0.4
wtype -k Return 2>/dev/null
sleep 2.5
grim "${OUT}-after.png" 2>/dev/null

"${IPC[@]}" unlock >/dev/null 2>&1
sleep 1
echo "status: $("${IPC[@]}" status 2>&1)"
echo "captures: ${OUT}-locked.png ${OUT}-after.png"
