---
name: webpack_project_architecture
description: Use when planning webpack folders, entries or env configs.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Webpack, Architecture, Build]
    related_skills: [webpack_project_scaffolding, webpack_dependency_setup]
---

# Webpack Project Architecture

Defines a webpack 5 project's folder layout, entry points, output naming and how development and production configuration are split and merged. Produces the structure and config plan; creating the runnable files is `webpack_project_scaffolding`, installing and wiring packages is `webpack_dependency_setup`.

## When to Use

- Starting a webpack app and deciding where source, static files, config and build output go.
- Adding a new entry (multi-page app, admin bundle, polyfill) or reshaping `entry`/`output`.
- Splitting one `webpack.config.js` into common, development and production configs.

Don't use for: first-time package installation or loader wiring; webpack 4 or older projects.

## Prerequisites

Know the runtime target (browser, Node, worker), the number of pages/entries and the hosting path (`publicPath`). Node and npm installed; check with `terminal`.

## How to Run

Decide layout → map entries and outputs → split configs with `webpack-merge` → verify both builds. Skeletons live in `templates/webpack.common.js`, `templates/webpack.dev.js` and `templates/webpack.prod.js`; patterns and trade-offs in `references/layout-and-configs.md`.

## Quick Reference

| Decision | Default in a new project |
| --- | --- |
| Layout | `src/` source, `dist/` generated output, configs at repo root, `public/` for verbatim files |
| `entry` | string for one app; object syntax from two chunks upward |
| `output.path` | `path.resolve(__dirname, "dist")` |
| `output.filename` | `[name].bundle.js` in dev, `[name].[contenthash].bundle.js` in prod |
| `output.clean` | `true` so stale hashed files do not pile up |
| `output.publicPath` | default `"auto"`; explicit CDN or subpath URL when served elsewhere |
| `mode` | `development` for dev config, `production` for prod config |
| `devtool` | `inline-source-map` in dev, `source-map` in prod |

## Procedure

1. **Inventory the surfaces.** List pages, workers, embed bundles and shared vendor code; every independent dependency graph is an entry.
2. **Lay out folders.** `src/` holds JS modules and styles imported by them, `public/` holds files copied verbatim (favicon, robots.txt), `dist/` is generated and git-ignored. Tests follow the repo layout.
3. **Choose entry syntax.** String `entry: "./src/index.js"` for one app; object `entry: { app: "./src/app.js", admin: "./src/admin.js" }` for several; arrays for files that must load in order (polyfills first); `dependOn` for shared entries. `dependOn` and `runtime` cannot be combined on one entry, runtime cannot equal an entry name, and `dependOn` cannot be circular.
4. **Fix output once.** One `output` object for every entry: absolute `path`, `filename` with `[name]` (plus `[contenthash]` in prod), `clean: true`, `publicPath` when assets come from a CDN or subpath, `assetModuleFilename` for emitted static assets.
5. **Split configs.** `webpack.common.js` keeps entry, output base, module rules and shared plugins; `webpack.dev.js` sets `mode: "development"`, `devtool`, `devServer`; `webpack.prod.js` sets `mode: "production"`, prod `devtool` and hashed filenames. Merge each with `merge(common, {...})` from `webpack-merge`.
6. **Point scripts at the split.** `build` → `webpack --config webpack.prod.js`; `start` → `webpack serve --config webpack.dev.js`; optional `build:dev` → `webpack --config webpack.dev.js`.
7. **Let mode do its job.** `production` enables minification, deterministic ids, tree shaking flags and DefinePlugin `process.env.NODE_ENV`; `development` uses eval source maps, named ids and memory cache; `none` disables defaults. Don't add plugins mode already enables.
8. **Verify both configs.** Run both builds through `terminal`: dev output is unhashed, prod output is hashed and minified, and one output exists per entry.

## Pitfalls

- ESM vs CJS: `import`/`export` in config or source needs `"type": "module"` in `package.json` (or `.mjs`/`.cjs` filenames matching the syntax). With `"type": "commonjs"`, webpack 5.114 parses `.js` as CommonJS and fails with `import and export may appear only with sourceType: module`.
- A fixed `output.filename` with several entries makes them overwrite each other; include `[name]`.
- `clean: true` empties `dist/` on every build; never keep hand-written files there.
- `mode` defaults to `production` when omitted, silently minifying development builds.
- Changing `publicPath` after launch breaks lazy chunks and emitted assets; decide before shipping.
- Relative paths resolve from the working directory; always build them with `path.resolve(__dirname, ...)`.

## Verification

`npm run build` (prod config) and `webpack --config webpack.dev.js` both compile without errors, `dist/` holds hashed files only in production, and every entry maps to its own output file.
