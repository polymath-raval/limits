// Record reports/replay/report.html as reports/replay/replay.mp4: the player card, two frames a month at 8 fps
// (1× speed, 4 months a second), held 1.5 s on each rebalance. Needs Playwright (Chromium) and ffmpeg.
// Run from portfolio-sim/:  node tools/replay_video.js
const {chromium} = require("playwright");
const {execFileSync} = require("child_process");
const fs = require("fs"), path = require("path"), os = require("os");
(async () => {
  const page_ = path.resolve("reports/replay/report.html"), out = path.resolve("reports/replay/replay.mp4");
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "replay-"));
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 1280, height: 1100}, deviceScaleFactor: 1, colorScheme: "light"});
  await p.goto("file://" + page_);
  await p.waitForTimeout(300);
  const {T, trades} = await p.evaluate(() => ({T: window.replay.T, trades: window.replay.trades}));
  const card = await p.$("section.card");
  let n = 0;
  const shot = async () => { await card.screenshot({path: path.join(dir, `f${String(n++).padStart(5, "0")}.png`)}); };
  for (let t = 0; t < T; t++) {
    await p.evaluate(i => window.replay.seek(i), t);
    const reps = trades.includes(t) ? 12 : t === T - 1 ? 24 : 2;
    await shot();
    for (let k = 1; k < reps; k++) fs.copyFileSync(path.join(dir, `f${String(n - 1).padStart(5, "0")}.png`), path.join(dir, `f${String(n++).padStart(5, "0")}.png`));
  }
  await b.close();
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", "8", "-i", path.join(dir, "f%05d.png"),
    "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26",
    "-movflags", "+faststart", out]);
  fs.rmSync(dir, {recursive: true});
  console.log(`Wrote ${out}: ${n} frames, ${(n / 8).toFixed(0)} s, ${(fs.statSync(out).size / 1e6).toFixed(1)} MB`);
})();
