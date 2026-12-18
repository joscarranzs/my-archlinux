# Layout and configuration patterns

## Typical layout

```
my-app/
├── package.json
├── package-lock.json
├── webpack.common.js
├── webpack.dev.js
├── webpack.prod.js
├── public/            # copied verbatim (favicon, robots.txt)
├── src/
│   ├── index.js       # entry
│   ├── index.html     # HtmlWebpackPlugin template
│   ├── styles/
│   └── assets/        # imported images, fonts
└── dist/              # generated, git-ignored
```

## Entry patterns

| Pattern | Syntax | When |
| --- | --- | --- |
| single | `entry: "./src/index.js"` | one app, one chunk |
| object | `entry: { app: "./src/app.js", admin: "./src/admin.js" }` | one chunk per page or surface |
| multi-main array | `entry: { app: ["./src/polyfills.js", "./src/index.js"] }` | several files merged into one chunk, loaded in order |
| dependOn | `admin: { import: "./src/admin.js", dependOn: "app" }` | one entry shares another entry's modules |
| vendor | separate `vendor` entry or `optimization.splitChunks` | long-cached third-party code |
| runtime | `runtime: "single"` entry description | one runtime chunk for all entries |

- String syntax is shorthand for `{ main: "./src/index.js" }`; object syntax is the scalable default.
- `dependOn` and `runtime` cannot be combined on a single entry; `runtime` cannot equal an entry name; `dependOn` cannot be circular.

## output fields

| Field | Purpose |
| --- | --- |
| `path` | absolute output directory, `path.resolve(__dirname, "dist")` |
| `filename` | bundle name; `[name]` entry/chunk name, `[contenthash]` content hash, `[chunkhash]`, `[id]`, `[fullhash]` |
| `clean` | `true` empties `path` before each build |
| `publicPath` | URL prefix for emitted files; default `"auto"`; set for CDN or subpath hosting |
| `assetModuleFilename` | default `[hash][ext][query]` for `asset/resource`; e.g. `assets/[name].[contenthash][ext]` |
| `chunkFilename` | async and split chunks; defaults to the `filename` pattern |

- Use `[contenthash]` in production for long-term caching; dev keeps `[name].bundle.js` for readable output.
- There is exactly one `output` object, whatever the number of entries.

## Environment split

| File | Holds |
| --- | --- |
| `webpack.common.js` | `entry`, output base (`path`, dev-style `filename`, `clean`), shared `module.rules`, shared plugins |
| `webpack.dev.js` | `mode: "development"`, `devtool: "inline-source-map"`, `devServer` |
| `webpack.prod.js` | `mode: "production"`, `devtool: "source-map"`, `output.filename` with `[contenthash]` |

- `merge(common, envConfig)` from `webpack-merge` is the documented split; arrays (plugins, rules) concatenate, so a plugin in common must not be repeated in an env file.
- Alternative: one config exporting `(env, argv) => config` that branches on `argv.mode`; use it when only a few keys differ.
- `--env` passes custom flags to the function form; `--mode` selects `development`, `production` or `none`.
- The CLI `--mode` overrides `mode` in the config file (verified: config `production` plus `--mode development` produced the eval-based dev build).

## Mode defaults worth knowing

| Option | development | production |
| --- | --- | --- |
| `process.env.NODE_ENV` (DefinePlugin) | development | production |
| `devtool` | `eval` | `false` |
| `cache` | memory | `false` |
| `optimization.minimize` | `false` | `true` |
| `optimization.usedExports` / `concatenateModules` | false | true |
| `performance.hints` | false | `warning` |

`mode: "none"` disables every default; omitting `mode` means `production`.

## devServer notes

- `devServer: { static: "./dist", hot: true, port: 8080, historyApiFallback: true }` for an SPA; `historyApiFallback` serves `index.html` for client-side routes.
- The dev server compiles in memory; `dist/` is not updated while `webpack serve` runs.
- `webpack --config webpack.dev.js` is a valid compile check without starting the server (verified with devServer set and webpack-dev-server not loaded).
