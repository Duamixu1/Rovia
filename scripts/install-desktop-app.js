const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");

const rootDir = path.resolve(__dirname, "..");
const distDir = path.join(rootDir, "dist");
const desktopDir = path.join(os.homedir(), "Desktop");
const appName = "Rovia.app";

function findAppBundle(currentDir) {
  const entries = fs.readdirSync(currentDir, { withFileTypes: true });

  for (const entry of entries) {
    const entryPath = path.join(currentDir, entry.name);

    if (entry.isDirectory() && entry.name === appName) {
      return entryPath;
    }

    if (entry.isDirectory()) {
      const nestedMatch = findAppBundle(entryPath);

      if (nestedMatch) {
        return nestedMatch;
      }
    }
  }

  return "";
}

if (!fs.existsSync(distDir)) {
  throw new Error("dist 目录不存在，请先运行打包。");
}

const appBundlePath = findAppBundle(distDir);

if (!appBundlePath) {
  throw new Error("没有找到 Rovia.app，请先运行 npm run build:mac。");
}

const desktopAppPath = path.join(desktopDir, appName);

fs.rmSync(desktopAppPath, { recursive: true, force: true });
execFileSync("ditto", [appBundlePath, desktopAppPath], {
  stdio: "inherit"
});

console.log(`Installed desktop app to ${desktopAppPath}`);
