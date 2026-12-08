// Bundle once, then render a list of frames as PNG stills (for quick visual checks).
// usage: node scripts/stills.mjs <outDir> <scale> <frame> [frame...]
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';

const [outDir, scale, ...frames] = process.argv.slice(2);
fs.mkdirSync(outDir, {recursive: true});
const browser = process.env.REMOTION_BROWSER ?? '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
const chromiumOptions = {gl: 'swangle'};
const inputProps = process.env.DEBUG_CAM ? {debugCam: JSON.parse(process.env.DEBUG_CAM)} : {};
const composition = await selectComposition({serveUrl, id: 'HanksLastQuestion', browserExecutable: browser, chromiumOptions, inputProps});
for (const f of frames.map(Number)) {
  const t = Date.now();
  await renderStill({
    composition, serveUrl, frame: f, output: path.join(outDir, `f${String(f).padStart(4, '0')}.png`),
    scale: Number(scale), browserExecutable: browser, chromiumOptions, timeoutInMilliseconds: 120000,
    overwrite: true, inputProps,
  });
  console.log(`frame ${f} ${(Date.now() - t) / 1000}s`);
}
