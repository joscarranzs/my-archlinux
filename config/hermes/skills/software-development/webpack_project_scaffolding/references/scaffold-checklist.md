# Scaffold checklist

File-by-file, what `webpack_project_scaffolding` creates and why.

## package.json

- `"private": true` for applications (prevents accidental `npm publish`).
- `"type": "module"` so `.js` config and sources parse as ESM.
- `scripts`: `build` runs `webpack --mode production`; `start` runs `webpack serve --mode development --open`; optional `watch`.
- `devDependencies`: webpack, webpack-cli, webpack-dev-server, plus css-loader, style-loader and html-webpack-plugin when the template includes them.
- No `dependencies` until the app imports a runtime library.

## webpack.config.js

- `import path from "node:path"` and `fileURLToPath(import.meta.url)` to derive `__dirname` in ESM.
- `entry: "./src/index.js"`.
- `output: { path: path.resolve(__dirname, "dist"), filename: "[name].bundle.js", clean: true }`.
- `module.rules`:
  - `{ test: /\.css$/i, use: ["style-loader", "css-loader"] }`
  - `{ test: /\.(png|svg|jpg|jpeg|gif|webp)$/i, type: "asset/resource" }`
- `plugins: [new HtmlWebpackPlugin({ template: "./src/index.html" })]`.
- `devServer: { static: "./dist", hot: true }`.
- No `mode` key in the file: the scripts pass `--mode`.

## src/

- `src/index.js`: the entry; imports CSS and renders into the DOM.
- `src/index.html`: template with `<title>` and the root element.
- `src/styles/`, `src/assets/` when they grow.

## Verify

```bash
npm run build      # dist/index.html + dist/main.bundle.js, minified (production)
npm run start      # http://localhost:8080, live reload
npm ls --depth=0   # only devDependencies listed
```

## .gitignore

```
node_modules/
dist/
```

Keep `package-lock.json` committed.
