#!/bin/sh
# Rebuild the benchmark corpus from this machine, so the README numbers can be
# reproduced instead of trusted.
#
#   sh scripts/corpus.sh /tmp/saver-corpus
#
# Nothing here is synthesised: every file is the real output of a real command.
set -eu

OUT="${1:-/tmp/saver-corpus}"
mkdir -p "$OUT"
cd "$OUT"

echo "journal..."
journalctl -b -n 3000 --no-pager > 01-journal.log 2>/dev/null || true

echo "diff..."
( cd "${HOME}/.dotfiles" && git log -3 -p > "$OUT/04-gitdiff.patch" 2>/dev/null ) || true

echo "systemd table..."
systemctl list-units --all --no-pager > 07-units.txt 2>/dev/null || true

echo "path and size lists..."
find "${HOME}/.dotfiles" -type f -not -path '*/.git/*' > 08-find.txt 2>/dev/null || true
du -ah "${HOME}/.dotfiles" 2>/dev/null | sort -h > 09-du.txt || true

echo "grep..."
grep -rn "def " "${HOME}/.dotfiles/config/hermes" --include=*.py > 10-grep.txt 2>/dev/null || true

echo "package list..."
pacman -Q > 11-pacman.txt 2>/dev/null || rpm -qa > 11-pacman.txt 2>/dev/null || true

cat > manifest.json <<'JSON'
{
  "01-journal.log": {"tool": "terminal", "command": "journalctl -b -n 3000"},
  "04-gitdiff.patch": {"tool": "terminal", "command": "git log -3 -p"},
  "07-units.txt": {"tool": "terminal", "command": "systemctl list-units --all"},
  "08-find.txt": {"tool": "terminal", "command": "find"},
  "09-du.txt": {"tool": "terminal", "command": "du -ah | sort -h"},
  "10-grep.txt": {"tool": "terminal", "command": "grep -rn"},
  "11-pacman.txt": {"tool": "terminal", "command": "pacman -Q"}
}
JSON

echo "corpus ready in $OUT"
echo "run: python scripts/bench.py $OUT"
