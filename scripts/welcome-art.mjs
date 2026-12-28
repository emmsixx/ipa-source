// Both clients load the same logo layers. Use sharp from T3's scripts workspace.
import { createRequire } from "node:module";
import { resolve } from "node:path";

const sharp = createRequire(resolve("scripts/package.json"))("sharp");
const assets = "apps/mobile/assets";
const mark = process.argv[2];

// Match the 3x artwork and the position of the mark in welcomeMotion.ts.
function render(width, height, centerY, foreground, background = "none") {
  return sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg"
    width="${3 * width}" height="${3 * height}" viewBox="0 0 ${width} ${height}">
    <rect width="100%" height="100%" fill="${background}"/>
    <path transform="translate(${width / 2 - 63} ${centerY - 65.5})"
      d="${mark}" fill="${foreground}" fill-rule="evenodd"/>
  </svg>`));
}

for (const scheme of ["dark", "light"]) {
  const dark = scheme === "dark";
  const ink = dark ? "white" : "black";
  const layer = dark ? "mark.png" : "light/mark.png";
  await render(140, 108, 54, ink).toFile(`${assets}/welcome-motion/${layer}`);
  await render(640, 380, 168, ink, dark ? "black" : "white")
    .toFile(`${assets}/splash/welcome-${scheme}.png`);
}
// Nitro falls back to a still if the animated artwork cannot load.
await render(640, 380, 136, "white", "black").toFile(`${assets}/welcome.jpg`);
