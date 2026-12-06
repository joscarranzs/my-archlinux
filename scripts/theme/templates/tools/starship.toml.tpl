# {{palette.name}}: {{palette.description}}

add_newline = true

# `ip` answers in ~1ms normally, but it can stall for half a second while the
# network stack reconverges (right after a resume, or during a wifi roam) and the
# default 500ms cap then prints a warning on every prompt. Give it headroom: the
# prompt only pays for it when the command is actually slow.
command_timeout = 1500

[character]
success_symbol = "[❯](bold {{accent.primaryInk}})"
error_symbol = "[❯](bold {{signal.red}})"

[directory]
truncation_length = 4
truncate_to_repo = true
style = "bold {{text.ink}}"

[git_branch]
symbol = " "
style = "bold {{accent.primaryInk}}"

[git_status]
style = "bold {{text.inkMuted}}"

# Symbols are plain text with an optional $count: starship does not parse them as
# format strings, so a `[bold #hex]` prefix is not a style, it is garbage that
# makes the whole segment disappear (it warned about `untracked` and rendered
# nothing). One colour comes from `style` above; the glyph carries the state.
conflicted = "="
ahead = "⇡${count}"
behind = "⇣${count}"
diverged = "⇕"
untracked = "?"
stashed = "📦"
modified = "!"
staged = "++$count"
renamed = "»"
deleted = "✘"

[cmd_duration]
min_time = 500
format = "took [$duration](bold {{accent.primaryInk}}) "

[python]
symbol = " "
style = "bold {{accent.primaryInk}}"

[nodejs]
symbol = " "
style = "bold {{accent.tertiary}}"

[rust]
symbol = " "
style = "bold {{signal.red}}"

[golang]
symbol = " "
style = "bold {{accent.primaryDeep}}"
