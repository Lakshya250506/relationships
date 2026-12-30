// CHROME=/path/to/chromium node verification/category-swatches/test.mjs
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = resolve(import.meta.dirname, "../../apps/web");
const { build, normalizePath } = createRequire(join(root, "package.json"))("vite");
const mocks = {
  "@clerk/clerk-react": "const getToken = async () => null; export const useAuth = () => ({ getToken });",
  "@/components/Layout": "export default ({ children }) => children;",
  "@/lib/api": `
    export const api = { categories: { list: async () => [
      { id: "custom", name: "Demo", color: "#123456" }
    ] } };
  `,
};

async function run() {
  const [bundle] = await build({
    root,
    configFile: false,
    define: { "process.env.NODE_ENV": JSON.stringify("production") },
    logLevel: "error",
    resolve: { alias: { "@": join(root, "src") }, dedupe: ["react", "react-dom", "react-router-dom"] },
    plugins: [{
      name: "synthetic-categories",
      enforce: "pre",
      resolveId(id) {
        const key = normalizePath(id).replace(normalizePath(join(root, "src")), "@");
        if (Object.hasOwn(mocks, key)) return "\0" + key;
      },
      load(id) { if (id.startsWith("\0")) return mocks[id.slice(1)]; },
    }],
    build: {
      write: false,
      lib: { entry: join(import.meta.dirname, "fixture.jsx"), name: "fixture", formats: ["iife"] },
    },
  });

  const dir = mkdtempSync(join(tmpdir(), "category-swatches-"));
  try {
    writeFileSync(join(dir, "fixture.js"), bundle.output[0].code);
    const html = join(dir, "index.html");
    writeFileSync(html, '<meta charset="utf-8"><div id="root"></div><script src="fixture.js"></script>');
    const result = execFileSync(process.env.CHROME || "chromium", [
      "--headless", "--disable-background-networking", "--user-data-dir=" + dir,
      "--enable-blink-features=ComputedAccessibilityInfo",
      "--virtual-time-budget=5000", "--dump-dom", pathToFileURL(html).href,
    ], { encoding: "utf8" });
    if (process.argv.includes("--keyboard")) {
      execFileSync("python3", [join(import.meta.dirname, "keyboard.py"), pathToFileURL(html).href], {
        stdio: "inherit",
      });
    }
    return result.match(/data-result="([^"]+)"/)?.[1];
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

assert.equal(await run(), "passed");
