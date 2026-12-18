# Dependency classification and conflict resolution

## dependencies vs devDependencies

| Package type | Section | Examples |
| --- | --- | --- |
| Runtime library imported by app code | `dependencies` | react, lodash, axios, date-fns |
| Build tool | `devDependencies` | webpack, webpack-cli, webpack-dev-server, webpack-merge |
| Loader | `devDependencies` | css-loader, style-loader, sass-loader, babel-loader, ts-loader |
| Plugin | `devDependencies` | html-webpack-plugin, mini-css-extract-plugin, copy-webpack-plugin |
| Transpiler, type checker, test runner, linter | `devDependencies` | typescript, eslint, jest |
| Polyfill imported by app code at runtime | `dependencies` | core-js |

npm docs: dependencies are installed wherever the package is installed; test harnesses and transpilers belong in `devDependencies`. `npm ci --omit=dev` (or `npm install --omit=dev`) skips devDependencies, so build tooling there is correct and runtime libraries elsewhere are mandatory.

## peerDependencies

Loaders and plugins declare the webpack major they support instead of bundling webpack:

| Package | Required peer (verified 2026-12-17) |
| --- | --- |
| webpack-cli 7.3.3 | `webpack ^5.101.0` (plus optional peers for reporters) |
| webpack-dev-server 6.4.1 | `webpack ^5.101.0` |
| css-loader 7.1.5 / style-loader 4.0.0 | `webpack ^5.27.0` |
| html-webpack-plugin 5.6.8 | `webpack ^5.20.0` |
| webpack-merge 6.0.1 | none |

Ranges move with releases: re-run `npm view <pkg> peerDependencies` before adopting a version. Some loaders also list `@rspack/core` as an optional alternative peer; missing optional peers are not errors.

## Reading the tree

```bash
npm ls --depth=0        # direct dependencies; non-zero exit on unmet/invalid
npm ls webpack          # every copy, direct or transitive
npm explain <pkg>       # chains that require a package
npm outdated            # current vs wanted vs latest
npm dedupe              # hoist duplicates when semver allows
```

- `npm ls` exiting non-zero is a build failure waiting to happen; fix before coding.
- Two copies of webpack (or a loader built for another major) cause "Cannot find module" and stale behaviour after upgrades.
- `npm explain` answers "who pulled this in" including transitive chains.

## Overrides (last resort)

```json
"overrides": {
  "some-transitive-pkg": "^2.1.0"
}
```

- Use when a transitive dependency has a bug or advisory and the direct dependant has not shipped a fix.
- Prefer bumping the direct dependency first; an override can mask incompatibilities.
- Record the reason in the PR and re-run the full build and app.

## Lockfile hygiene

- Commit `package-lock.json`; never edit it by hand.
- `npm ci` wipes `node_modules` and installs exactly the lockfile — the CI and fresh-machine command.
- `npm ci --omit=dev` proves a production install works with the current `dependencies` split.
- After any conflict resolution: `npm ci && npm run build`.
