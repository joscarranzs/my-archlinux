---
name: webpack_project_scaffolding
description: Use when scaffolding a webpack project from scratch.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Webpack, Scaffolding, Tooling]
    related_skills: [webpack_project_architecture, webpack_dependency_setup]
---

# Webpack Project Scaffolding

Creates a minimal, runnable webpack 5 project from an empty folder: `package.json`, `webpack.config.js`, a source entry, build and dev scripts, and only the loaders or plugins a plain app needs. Multi-entry layout and env splits belong to `webpack_project_architecture`; package classification and version conflicts to `webpack_dependency_setup`.

## When to Use

- The user asks for a new webpack project, starter, demo or to turn an empty repo into a webpack build.
- A tutorial or test project needs a working `npm run build` and `npm run start` fast.
- A repo lost its config skeleton and needs the minimal one restored.

Don't use for: migrating from another bundler; multi-page apps that need the split architecture first.

## Prerequisites

Node ≥ 18 and npm on PATH (check `node --version` and `npm --version` through `terminal`). Empty or prepared project directory.

## How to Run

Initialise the manifest → install the toolchain as dev dependencies → create `src/` files → write `webpack.config.js` → add scripts → build and inspect `dist/`. Start from `templates/package.json` and `templates/webpack.config.js`; the file-by-file rationale is in `references/scaffold-checklist.md`.

## Procedure

1. **Initialise `package.json`.** `npm init -y`, then set `"private": true`, `"type": "module"` (configs and sources use ESM, as the official docs do) and drop the placeholder `test` script. Name lowercase and hyphenated.
2. **Install the base toolchain as dev dependencies.** `npm install --save-dev webpack webpack-cli webpack-dev-server`. Add only what the app uses: `css-loader` and `style-loader` for CSS imported from JS, `html-webpack-plugin` for the HTML with injected bundle tag, `webpack-merge` only when splitting configs.
3. **Create the source files.** `src/index.js` as entry, `src/index.html` as template with title and root element, `src/` for imported modules and styles. Images go through built-in asset modules, not legacy `file-loader`/`url-loader`.
4. **Write `webpack.config.js`.** ESM default export without `mode` (scripts pass it): `entry: "./src/index.js"`, `output` with `path: path.resolve(__dirname, "dist")`, `filename: "[name].bundle.js"`, `clean: true`; `module.rules` for CSS (`use: ["style-loader", "css-loader"]`, style first because loaders run right-to-left) and images (`type: "asset/resource"`); `plugins: [new HtmlWebpackPlugin({ template: "./src/index.html" })]`; `devServer: { static: "./dist", hot: true }`.
5. **Add scripts.** `"build": "webpack --mode production"`, `"start": "webpack serve --mode development --open"`, optional `"watch": "webpack --mode development --watch"`. The CLI flag overrides `mode` in config anyway.
6. **Build and verify.** `npm run build` prints `compiled successfully` and writes `dist/index.html` plus the bundle; inspect that the script tag points at the emitted file. Production output is minified.
7. **Smoke-test the dev server.** `npm run start` serves on `http://localhost:8080` with live reload by default; confirm the page loads, then stop it.
8. **Ignore artifacts.** Add `node_modules/` and `dist/` to `.gitignore`; commit `package-lock.json`.

## Pitfalls

- `npm init -y` writes `"type": "commonjs"`; webpack 5.114 then rejects ESM source with `import and export may appear only with sourceType: module`. Set `"type": "module"` or use `.cjs`/`.mjs` names with matching syntax.
- `html-webpack-plugin` without `template` generates a bare HTML shell lacking your root element.
- webpack 5 needs no babel for plain JS and no `file-loader`, `url-loader` or `raw-loader`; adding them duplicates assets or config.
- Omitting `--mode` or `mode` builds production by default: slow and minified during development.
- The `main` field that `npm init` writes is noise for an app; `private: true` is the guard that matters.
- Scripts must be run through `terminal`, not guessed: a wrong filename in the script fails the build immediately.

## Verification

`npm run build` succeeds and produces `dist/index.html` plus one bundle referenced by it, `npm run start` serves the page, and `npm ls --depth=0` shows webpack, webpack-cli and every loader under devDependencies.
