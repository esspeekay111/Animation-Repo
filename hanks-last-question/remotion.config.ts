import {Config} from '@remotion/cli/config';
import fs from 'fs';

// Software WebGL (SwiftShader via ANGLE) works in headless Chromium without a GPU.
Config.setChromiumOpenGlRenderer('swangle');

// Use a locally installed Chrome Headless Shell when one is available, so rendering
// does not need to download a browser. Override with REMOTION_BROWSER=/path/to/chrome.
const candidates = [
  process.env.REMOTION_BROWSER,
  '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell',
].filter(Boolean) as string[];
const browser = candidates.find((p) => fs.existsSync(p));
if (browser) {
  Config.setBrowserExecutable(browser);
}

Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(94);
Config.setPixelFormat('yuv420p');
Config.setCodec('h264');
Config.setCrf(18);
Config.setOverwriteOutput(true);
Config.setConcurrency(Number(process.env.REMOTION_CONCURRENCY ?? 2));
// three.js scenes can take a while to compile shaders on a software renderer
Config.setDelayRenderTimeoutInMilliseconds(120000);
