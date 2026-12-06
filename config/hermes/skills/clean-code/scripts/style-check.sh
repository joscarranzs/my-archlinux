#!/usr/bin/env bash
# Read-only style gate: detect the project type, run its formatter in check mode
# and its linter. Never rewrites files, never installs anything.
#
# Usage: style-check.sh [dir]      (default: current directory)
# Exit:  0 clean, 1 findings, 2 bad usage.
set -uo pipefail

root="${1:-.}"
cd "$root" 2>/dev/null || { printf 'no such directory: %s\n' "$root" >&2; exit 2; }
printf 'style check in %s\n' "$PWD"

failed=()
ran=()
have() { command -v "$1" >/dev/null 2>&1; }

step() {
  local label="$1"
  shift
  printf '\n== %s\n' "$label"
  ran+=("$label")
  "$@" || failed+=("$label")
}

skip() { printf '\n-- skip %s (%s)\n' "$1" "$2"; }

# ---------------------------------------------------------------- Python
if [ -f pyproject.toml ] || [ -f setup.py ] || [ -f requirements.txt ]; then
  if have ruff; then
    step 'ruff format --check' ruff format --check .
    step 'ruff check' ruff check .
  elif have black; then
    step 'black --check' black --check .
  else
    skip python 'no ruff or black installed'
  fi
fi

# ------------------------------------------------------------ JS / TS
if [ -f package.json ]; then
  if [ -x node_modules/.bin/prettier ]; then
    step 'prettier --check' node_modules/.bin/prettier --check .
  else
    skip prettier 'not installed in node_modules'
  fi
  if [ -x node_modules/.bin/eslint ]; then
    step 'eslint' node_modules/.bin/eslint .
  else
    skip eslint 'not installed in node_modules'
  fi
fi

# ---------------------------------------------------------------- Rust
if [ -f Cargo.toml ]; then
  if have cargo; then
    step 'cargo fmt --check' cargo fmt --all -- --check
    step 'cargo clippy' cargo clippy --all-targets --quiet
  else
    skip rust 'cargo not found'
  fi
fi

# ------------------------------------------------------------------ Go
if [ -f go.mod ]; then
  if have gofmt; then
    printf '\n== gofmt -l\n'
    ran+=('gofmt -l')
    unformatted="$(gofmt -l . )"
    if [ -n "$unformatted" ]; then
      printf '%s\n' "$unformatted"
      failed+=('gofmt -l')
    else
      printf 'clean\n'
    fi
  else
    skip gofmt 'gofmt not found'
  fi
  if have go; then step 'go vet' go vet ./...; fi
fi

# --------------------------------------------------------------- Shell
mapfile -t sh_files < <(find . -name '*.sh' -not -path './.git/*' -not -path './node_modules/*' | head -50)
if [ "${#sh_files[@]}" -gt 0 ]; then
  printf '\n== bash -n (%d files)\n' "${#sh_files[@]}"
  ran+=('bash -n')
  for f in "${sh_files[@]}"; do
    bash -n "$f" || failed+=("bash -n $f")
  done
  if have shellcheck; then
    step 'shellcheck' shellcheck "${sh_files[@]}"
  else
    skip shellcheck 'not installed'
  fi
fi

# ------------------------------------------------------------- Summary
printf '\n---- summary\n'
if [ "${#ran[@]}" -eq 0 ]; then
  printf 'nothing detected: no pyproject.toml, package.json, Cargo.toml, go.mod or *.sh\n'
  exit 0
fi
printf 'ran: %s\n' "${ran[*]}"
if [ "${#failed[@]}" -eq 0 ]; then
  printf 'result: clean\n'
  exit 0
fi
printf 'result: FAILED\n'
printf '  %s\n' "${failed[@]}"
exit 1
