---
name: webpack_dependency_setup
description: Use when installing webpack loaders, plugins or packages.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Webpack, Npm, Dependencies]
    related_skills: [webpack_project_scaffolding, webpack_project_architecture]
---

# Webpack Dependency Setup

Installs, classifies and wires the npm packages a webpack 5 build needs — core tooling, loaders, plugins and app libraries — keeps runtime dependencies apart from build tooling, and resolves peer or duplicate-version conflicts. Assumes the project exists; creating its files is `webpack_project_scaffolding`.

## When to Use

- Adding a loader, plugin or app library to an existing webpack project.
- Deciding whether a package belongs in `dependencies` or `devDependencies`.
- The install fails with peer errors, duplicate packages appear, or the build breaks after an upgrade.

Don't use for: creating a project from zero; major webpack migrations without reading release notes.

## Prerequisites

A `package.json` and committed `package-lock.json`. Check registry state through `terminal`: `npm view <pkg> version`, `npm view <pkg> peerDependencies`, `npm view <pkg> engines`.

## How to Run

Install tooling with `npm install --save-dev <packages>` and runtime libraries with `npm install <packages>`, then wire each loader by package name in `module.rules` and each plugin by ESM import in `plugins`. Classification and conflict recipes live in `references/dependency-rules.md`.

## Quick Reference

```bash
npm install --save-dev webpack webpack-cli webpack-dev-server
npm install --save-dev html-webpack-plugin css-loader style-loader
npm install lodash               # runtime library bundled into the app
npm ls --depth=0                 # direct dependencies as resolved
npm ls webpack                   # every copy of webpack in the tree
npm explain css-loader           # why a package is in the tree
npm outdated                     # available updates
npm dedupe                       # collapse duplicates when ranges allow
npm ci --omit=dev                # production install from lockfile
```

## Procedure

1. **Classify before installing.** `dependencies` = code the app imports at runtime (react, lodash, axios, core-js). `devDependencies` = everything used to build, test, lint or serve: webpack, webpack-cli, webpack-dev-server, loaders, plugins, transpilers, test runners. npm docs are explicit: never put test harnesses or transpilers in `dependencies`.
2. **Check compatibility first.** Compare `npm view <pkg> version peerDependencies engines` with the installed webpack (`npm ls webpack`). Known-good current set (verified 2026-12-17): webpack-cli 7.3.3 (peer `webpack ^5.101.0`), webpack-dev-server 6.4.1 (peer `webpack ^5.101.0`), css-loader 7.1.5, style-loader 4.0.0 (peer `webpack ^5.27.0`), html-webpack-plugin 5.6.8 (peer `webpack ^5.20.0`), webpack-merge 6.0.1.
3. **Install with the right flag.** `--save-dev` for tooling, no flag for runtime libraries; one command per group keeps `package.json` sections clean. Never hand-edit `node_modules/`.
4. **Wire loaders in `module.rules`.** Loader package names must equal installed names; `use` arrays run right-to-left, so `["style-loader", "css-loader"]` reads style first, css second. Prefer built-in asset modules (`asset/resource`, `asset/inline`, `asset/source`) over `file-loader`, `url-loader`, `raw-loader` on webpack 5.
5. **Wire plugins in `plugins`.** `import HtmlWebpackPlugin from "html-webpack-plugin"` then `plugins: [new HtmlWebpackPlugin({ template: "./src/index.html" })]`. A plugin instanced twice runs twice; shared plugins stay in the common config only.
6. **Verify the tree.** `npm ls --depth=0` shows no `UNMET`/`invalid`; `npm ls webpack` shows exactly one copy. Two webpack copies or a loader built for another major explain missing-module errors and stale behaviour.
7. **Resolve conflicts at the source.** Read the peer error: usually a webpack 4 era package or a major loader bump. Align the compatible major and reinstall. Use `package.json` `overrides` only for a transitive dependency you cannot bump directly, and state the reason.
8. **Lock and prove a clean install.** Commit `package-lock.json`; `npm ci && npm run build` must pass from scratch, and `npm ci --omit=dev` must also succeed when deployment installs production dependencies only.

## Pitfalls

- Installing a loader into `dependencies` bloats production installs; installing an imported runtime library with `-D` breaks `npm ci --omit=dev`.
- Peer errors are not fixed with `--legacy-peer-deps` or `--force` unless the user accepts the risk; they hide a real major mismatch.
- `npm install <pkg>@latest` can jump a major version; read the changelog or pin the compatible major.
- Global installs (`npm install -g`) are invisible to the project; the build resolves only from local `node_modules`.
- A package's `engines` may require a newer Node than the machine has; check before adopting.
- Removing `node_modules` by hand without the lockfile invites silent upgrades; reinstall with `npm ci`.

## Verification

`npm ls --depth=0` is clean, `npm ls webpack` lists a single copy, `npm ci && npm run build` passes from a fresh install, and every loader or plugin named in the config resolves to a package in the right section of `package.json`.
