# Repository mapping playbook

## GitHub metadata with gh

```bash
gh repo view <owner>/<repo> --json name,description,primaryLanguage,languages,defaultBranchRef,licenseInfo,repositoryTopics,updatedAt
gh api repos/{owner}/{repo}/git/trees/{branch}?recursive=1 --jq '.tree[].path'
gh api repos/{owner}/{repo} --jq '{branch: .default_branch, size_kb: .size, pushed: .pushed_at}'
gh search code 'pattern' --repo <owner>/<repo> --json path,url
gh repo clone <owner>/<repo>
```

- `{owner}` and `{repo}` placeholders are expanded by `gh api` from the current directory or `GH_REPO`.
- Adding `-f`/`-F` switches the HTTP method to POST; keep GET filters as `?query` in the URL.
- `gh search code` filters: `--repo`, `--owner`, `--language`, `--filename`, `--extension`, `--match file|path`; it is the legacy search engine (no regex, results may differ from github.com).
- For high-fidelity analysis prefer `gh repo clone`, then local `search_files`/`read_file`.

## Local tree inventory

```bash
git ls-files | wc -l
git ls-files 'docs/*'
tree -L 2 -I 'node_modules|.git|dist|build|vendor|__pycache__'
```

- `tree` is installed here; `ctags`, `cloc`, `tokei`, `ast-grep` are not.
- Check `.gitignore` for generated directories before treating them as structure.
- Check submodules (`.gitmodules`) and LFS (`.gitattributes`) so the map does not claim absent files.

## Manifests to read

| Ecosystem | File | Read for |
| --- | --- | --- |
| Python | `pyproject.toml`, `setup.cfg`, `requirements*.txt`, `Pipfile` | project metadata, `[project.scripts]` entry points, dependencies, packages |
| JS/TS | `package.json`, `pnpm-workspace.yaml`, `turbo.json`, `nx.json`, `lerna.json` | scripts, `bin`, workspaces, engines, dependencies vs devDependencies |
| Go | `go.mod`, `go.work` | module path, Go version, requires, workspace modules |
| Rust | `Cargo.toml` | `[workspace] members`, bins/libs, dependencies |
| Java/Kotlin | `pom.xml`, `build.gradle(.kts)`, `settings.gradle` | modules, plugins, dependencies |
| PHP | `composer.json` | `require`, `autoload`, `scripts` |
| Ruby | `Gemfile`, `*.gemspec` | groups, dependencies, executables |
| Nix | `flake.nix` | inputs, outputs, packages |
| Containers | `Dockerfile`, `compose.yaml`/`docker-compose.yml` | build contexts, services, ports |
| Task runners | `Makefile`, `justfile`, `Taskfile.yml` | entry commands (test, build, lint, run) |

## Layer taxonomy

| Layer | Typical content |
| --- | --- |
| Interface / entry | HTTP handlers, CLI commands, UI components, webhook/queue consumers |
| Application | orchestration, validation, transactions, use cases |
| Domain | entities, business rules, pure logic |
| Infrastructure | DB/repositories, external clients, config, migrations |
| Tests / tooling / docs | tests, scripts, CI workflows, docs, fixtures |

- Assign by behaviour observed in code; a `utils/` folder can hold domain rules and a `domain/` folder can hold glue.
- Small repos may not earn every layer; don't force the taxonomy.

## Dependency extraction

- Local imports: `search_files` for `from x import`, `import x`, `require(`, `from '...'`, `use crate::`, `import ... from`.
- Classify internal vs external by module prefix or relative path; reserve externals from the manifest.
- Monorepo edges: workspace dependency entries (`workspace:*`), Cargo members, `go.work`, Nx/Turbo project graph; render as `pkg-a -> pkg-b`.
- Findings to flag: import cycles, domain importing infrastructure, duplicate helpers copied across modules, modules nobody imports (candidates for dead code).

## CI/CD and automation files

| File | What to extract |
| --- | --- |
| `.github/workflows/*.yml` | `on` triggers, `jobs.*` runners, steps (test/lint/build/deploy), matrices, env, services |
| `.github/CODEOWNERS` | ownership boundaries per path |
| `.github/dependabot.yml` | ecosystems and update cadence |
| `Dockerfile`, compose | images, build contexts, runtime services |
| `Makefile`, `justfile` | canonical local commands |
| k8s/terraform/ansible, `fly.toml`, `vercel.json`, etc. | deploy topology |

One table row per workflow file: trigger → jobs → command path validated/deployed.

## History hints

```bash
git log --stat --oneline -20
git log --name-status --diff-filter=R -5     # renames
git log --oneline --since='3 months ago' -- src/
gh pr list --state merged --limit 20 --json number,title,mergedAt
```

Use history only to explain recent structure; the runtime flow is a separate skill.
