// Full-quality picture render in resumable chunks (video only; the mixed audio is added by
// scripts/mix.py). Finished chunks are kept, so a stopped render resumes at the first missing
// chunk. When every chunk exists they are joined losslessly into out/video.mp4.
// Several workers can run at once (each has its own browser, so its own software GPU):
// they claim chunks with lock files. order: up | down | mid.
// usage: node scripts/render.mjs [chunkFrames=270] [concurrency=1] [order=up]
import {bundle} from '@remotion/bundler';
import {renderMedia, selectComposition} from '@remotion/renderer';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const size = Number(process.argv[2] ?? 270);
const concurrency = Number(process.argv[3] ?? 1);
const order = process.argv[4] ?? 'up';
const out = path.resolve('out/chunks');
fs.mkdirSync(out, {recursive: true});
const browserExecutable = process.env.REMOTION_BROWSER ?? '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const chromiumOptions = {gl: 'swangle'};
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
const composition = await selectComposition({serveUrl, id: 'BrainOrganoids', browserExecutable, chromiumOptions});
const total = composition.durationInFrames;
const chunks = [];
for (let a = 0, i = 0; a < total; a += size, i++) {
  const b = Math.min(total - 1, a + size - 1);
  chunks.push({i, a, b, file: path.join(out, `c${String(i).padStart(2, '0')}_${a}-${b}.mp4`)});
}
const idx = chunks.map((c) => c.i);
const seq = order === 'down' ? [...idx].reverse() : order === 'mid' ? [...idx].sort((x, y) => Math.abs(x - idx.length / 2) - Math.abs(y - idx.length / 2)) : idx;
for (const k of seq) {
  const {i, a, b, file} = chunks[k];
  if (fs.existsSync(file) && fs.statSync(file).size > 0) continue;
  const lock = file.replace(/\.mp4$/, '.lock');
  try {
    fs.closeSync(fs.openSync(lock, 'wx'));
  } catch {
    continue; // another worker has it
  }
  const tmp = file.replace(/\.mp4$/, '.part.mp4');
  const t0 = Date.now();
  let last = -1;
  try {
    await renderMedia({
      composition, serveUrl, codec: 'h264', outputLocation: tmp, frameRange: [a, b], concurrency,
      browserExecutable, chromiumOptions, imageFormat: 'jpeg', jpegQuality: 94, crf: 16, pixelFormat: 'yuv420p',
      muted: true, timeoutInMilliseconds: 180000, overwrite: true,
      onProgress: ({progress}) => {
        const p = Math.floor(progress * 10);
        if (p !== last) {
          last = p;
          console.log(`[${order}] chunk ${i} [${a}-${b}] ${p * 10}%`);
        }
      },
    });
    fs.renameSync(tmp, file);
    console.log(`[${order}] chunk ${i} done in ${((Date.now() - t0) / 1000).toFixed(0)} s (${((Date.now() - t0) / 1000 / (b - a + 1)).toFixed(2)} s/frame)`);
  } finally {
    fs.rmSync(lock, {force: true});
  }
}
if (!chunks.every((c) => fs.existsSync(c.file))) {
  console.log(`[${order}] no free chunks left; waiting for other workers`);
  process.exit(0);
}
const list = chunks.map((c) => `file '${path.basename(c.file)}'`);
fs.writeFileSync(path.join(out, 'list.txt'), list.join('\n') + '\n');
execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(out, 'list.txt'), '-c', 'copy', path.resolve('out/video.mp4')]);
console.log(`picture: out/video.mp4 (${total} frames)`);
