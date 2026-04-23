const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");

const rootDir = path.resolve(__dirname, "..");
const buildDir = path.join(rootDir, "build");
const iconsetDir = path.join(buildDir, "icon.iconset");
const primaryPngPath = path.join(rootDir, "src", "assets", "roviaicon.png");
const svgSourcePath = path.join(rootDir, "src", "assets", "petTemplateSource.svg");
const fallbackPngPath = path.join(rootDir, "src", "assets", "petTemplate@2x.png");
const masterPngPath = path.join(buildDir, "icon-master.png");
const icnsPath = path.join(buildDir, "icon.icns");

const iconsetSizes = [
  ["icon_16x16.png", 16],
  ["icon_16x16@2x.png", 32],
  ["icon_32x32.png", 32],
  ["icon_32x32@2x.png", 64],
  ["icon_128x128.png", 128],
  ["icon_128x128@2x.png", 256],
  ["icon_256x256.png", 256],
  ["icon_256x256@2x.png", 512],
  ["icon_512x512.png", 512],
  ["icon_512x512@2x.png", 1024]
];

function removePath(targetPath) {
  fs.rmSync(targetPath, { recursive: true, force: true });
}

function run(command, args, options = {}) {
  execFileSync(command, args, {
    stdio: "inherit",
    ...options
  });
}

function ensureMasterPng() {
  fs.mkdirSync(buildDir, { recursive: true });

  if (fs.existsSync(primaryPngPath)) {
    fs.copyFileSync(primaryPngPath, masterPngPath);
    return;
  }

  if (fs.existsSync(svgSourcePath)) {
    const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "rovia-icon-"));

    try {
      run("qlmanage", ["-t", "-s", "1024", "-o", tempDir, svgSourcePath], {
        stdio: "ignore"
      });

      const renderedFile =
        fs
          .readdirSync(tempDir)
          .find((fileName) => fileName.endsWith(".png")) || "";

      if (renderedFile) {
        fs.copyFileSync(path.join(tempDir, renderedFile), masterPngPath);
        return;
      }
    } catch (_error) {
      // Fall back to the bundled PNG when Quick Look rendering is unavailable.
    } finally {
      removePath(tempDir);
    }
  }

  fs.copyFileSync(fallbackPngPath, masterPngPath);
}

function buildIconset() {
  removePath(iconsetDir);
  fs.mkdirSync(iconsetDir, { recursive: true });

  iconsetSizes.forEach(([fileName, size]) => {
    run("sips", ["-z", String(size), String(size), masterPngPath, "--out", path.join(iconsetDir, fileName)], {
      stdio: "ignore"
    });
  });
}

function buildIcns() {
  run("iconutil", ["-c", "icns", iconsetDir, "-o", icnsPath]);
}

ensureMasterPng();
buildIconset();
buildIcns();

console.log(`Built macOS app icon at ${icnsPath}`);
