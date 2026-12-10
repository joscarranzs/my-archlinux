# Is the skill actually reachable?

`check_skill.py` proves the file is well-formed. These three checks prove Hermes will offer
it and the user can invoke it. Run them from the Hermes source tree so the `agent` packages
import:

```bash
cd ~/.hermes/hermes-agent && python3 - <<'EOF'
import toolsets
from agent.prompt_builder import _skill_should_show
from agent.skill_utils import parse_frontmatter
from agent.skill_commands import get_skill_commands
from pathlib import Path

ats = set(toolsets.TOOLSETS)          # the environment's real toolset names
cmds = get_skill_commands()           # name -> slash command the session registers
resolved = {v.get("name"): k for k, v in cmds.items()}

for f in sorted(Path.home().glob(".hermes/skills/*/*/SKILL.md")):
    fm, _ = parse_frontmatter(f.read_text())
    cond = (fm.get("metadata") or {}).get("hermes") or {}
    print(f.parent.name, "visible:", _skill_should_show(cond, None, ats),
          "command:", resolved.get(f.parent.name, "MISSING"))
EOF
```

1. **Visible** — `False` means a `requires_toolsets` entry does not match a real toolset. The
   fix is the name (`file`, not `files`), never deleting the gate.
2. **Command present** — slash commands are slugified from the skill name (`_` → `-`).
   `MISSING` means a built-in command already owns that name or the skill is disabled; in the
   first case the skill stays reachable through `/skill <name>`.
3. **Counts agree** — the number of `SKILL.md` files under `skills/` (minus `templates/`)
   equals the number of registered commands; a mismatch is a skill the index never shows.

## Publishing to the versioned branch (this profile)

The live tree and the `skills` worktree are two copies, so syncing is explicit:

```bash
python3 - <<'EOF'
import shutil
from pathlib import Path
src = Path.home()/".hermes/skills"
dst = Path.home()/".local/share/hermes/skills/config/hermes/skills"
for p in src.rglob("SKILL.md"):
    if "hermes-agent" in p.parts or "templates" in p.parts:
        continue      # bundled skill stays out of the user's repo; templates ride along
    d, target = p.parent, dst/p.parent.relative_to(src)
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(d, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
EOF
```

Then run `check_skill.py` over every copied skill, commit one commit per category
(`feat(skills): ten design skills…`), push, and verify against the remote tree rather than
the worktree: `git ls-tree -r --name-only origin/skills | grep -c SKILL.md`. A clean local
tree only proves the commit exists, not that it landed.
