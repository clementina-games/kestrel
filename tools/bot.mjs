// A test player for KESTREL. Boots the card in the headless emulator and
// plays frame by frame (a breakpoint on fw_after stops every frame): it reads
// the Swarm, the shots and the Kestrel from memory, dodges shots coming down
// on it, lines up under a target and fires.
//   node tools/bot.mjs [--frames N] [--shots dir] [--every N] [--measure] [--idle] [--start-stage N]
// --idle never moves or fires (to watch the Swarm and the snare work).
// Cheats build only: --skip N clears stages (Select) until stage N + 1.
// --snareme walks under an open snare beam, then hunts the warden holding the ship.
// Prints a line per event and a summary (with --measure: CPU cycles per frame).
// The emulator plays the game's audio aloud: keep runs short.
import {spawnSync} from 'node:child_process';
import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

// The SDK checkout: CLEMENTINA_SDK, else a clementina-sdk beside this repo or beside its folder.
const repo = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const sdk = process.env.CLEMENTINA_SDK
  ?? [resolve(repo, '../clementina-sdk'), resolve(repo, '../../clementina-sdk')].find(d => existsSync(d))
  ?? resolve(repo, '../clementina-sdk');
const {startEmulatorProcess} = await import(join(sdk, 'packages/emulator-client/dist/node.js'));
const bin = join(process.env.HOME, '.clementina/bin');
const arg = (n, d) => { const i = process.argv.indexOf(n); return i < 0 ? d : process.argv[i + 1]; };
const MAXF = Number(arg('--frames', 3000));
const SHOTS = arg('--shots', null), EVERY = Number(arg('--every', 0));
const MEASURE = process.argv.includes('--measure'), IDLE = process.argv.includes('--idle');
const SKIP = Number(arg('--skip', 0)), SNAREME = process.argv.includes('--snareme');
if (SHOTS) mkdirSync(SHOTS, {recursive: true});
const L = {};
for (const line of readFileSync('build/kestrel.lbl', 'utf8').split('\n')) {
  const m = line.match(/^al ([0-9A-F]+) \.(\w+)$/); if (m) L[m[2]] = parseInt(m[1], 16);
}
const K = {LEFT: 0x50, RIGHT: 0x4F, Z: 0x1D, ENTER: 0x28, TAB: 0x2B, X: 0x1B};
const e = await startEmulatorProcess({executable: join(bin, 'clementina-automation'), sdRoot: resolve('build/sd')});
const c = e.client;
const held = new Set();
async function hold(keys) {
  for (const k of [...held]) if (!keys.includes(k)) { await c.setHidUsage(7, K[k], false); held.delete(k); }
  for (const k of keys) if (!held.has(k)) { await c.setHidUsage(7, K[k], true); held.add(k); }
}
const lo = L.e_state, hi = L.msg_t + 1;
async function snap() {
  const m = await c.readMemory(lo, hi - lo);
  const v = (n, i = 0) => m[L[n] - lo + i];
  const en = [];
  for (let i = 0; i < 50; i++) if (v('e_state', i)) en.push({i, st: v('e_state', i), x: v('e_x', i) - 16, y: v('e_y', i) - 32});
  const bul = [];
  for (let i = 0; i < 8; i++) if (v('b_on', i)) bul.push({x: v('b_x', i) - 16, y: v('b_y', i) - 32});
  return {en, bul, mode: (await c.readMemory(0x280, 3))[2], stage: v('stage'), lives: v('lives'), p: v('p_state'),
    px: v('p_x'), twin: v('p_twin'), cap: v('cap_state'), beam: v('beam_rows'), phase: v('phase'), alive: v('alive_n'),
    hits: v('hits'), sortie: v('sortie'), beamw: v('beam_w'), capw: v('cap_w'), nb: bul.length, divers: v('divers'),
    score: [v('score', 2), v('score', 1), v('score')].map(b => b.toString(16).padStart(2, '0')).join('')};
}
async function shot(name) {
  const vb = join(SHOTS, name + '.video.bin');
  writeFileSync(vb, Buffer.from(await c.video()));
  writeFileSync(join(SHOTS, name + '.png'), spawnSync(join(bin, 'clementina-render'), [vb]).stdout);
}
let frame = 0, last = {}, shotN = 0;
let workSum = 0, workN = 0, workMax = 0, tops = [], lastAfter = null;
const log = s => console.log(`f${frame} ${s}`);
try {
  await c.launchBoot();
  await c.addBreakpoint(L.fw_after);
  if (MEASURE) await c.addBreakpoint(L.frame_wait);
  let started = false;
  while (frame < MAXF) {
    if (!started) { await c.run(); started = true; } else await c.resume();
    let st; do { st = await c.state(); } while (st.running);
    if (MEASURE && st.pc === L.frame_wait) {
      const mode = (await c.readMemory(0x280, 3))[2];
      if (lastAfter !== null && mode === 2 && Number(st.cycles) - lastAfter < 200000) {
        const w = Number(st.cycles) - lastAfter; workSum += w; workN++; workMax = Math.max(workMax, w);
        tops.push(w); tops.sort((a, b) => b - a); tops.length = Math.min(tops.length, 6);
      }
      await c.resume(); do { st = await c.state(); } while (st.running);
    }
    if (MEASURE) lastAfter = Number(st.cycles);
    frame++;
    const s = await snap();
    for (const k of ['mode', 'stage', 'lives', 'p', 'twin', 'cap', 'phase', 'beamw'].concat(process.argv.includes('--verbose') ? ['nb', 'divers'] : [])) {
      if (s[k] !== last[k]) {
        log(`${k} ${last[k]} -> ${s[k]}  (stage ${s.stage} score ${s.score} lives ${s.lives} alive ${s.alive} hits ${s.hits})`);
        if (SHOTS && (k === 'cap' || k === 'twin' || k === 'phase' || k === 'p')) await shot(`e${String(shotN++).padStart(3, '0')}_${k}${s[k]}`);
      }
    }
    if (s.beam && !last.beam && SHOTS) await shot(`e${String(shotN++).padStart(3, '0')}_beam`);
    last = s;
    if (SHOTS && EVERY && frame % EVERY === 0) await shot(`f${String(frame).padStart(6, '0')}`);
    if (s.mode === 1) { await hold(frame % 40 < 2 ? ['ENTER'] : []); continue; }
    if (s.mode === 2 && s.stage <= SKIP && s.phase === 1) { await hold(frame % 8 < 2 ? ['TAB'] : []); continue; }
    if (s.mode !== 2 || s.p !== 0 || IDLE) { await hold([]); continue; }
    // the Kestrel's centre
    const w = s.twin ? 32 : 16, pc = s.px + w / 2;
    const keys = [];
    // danger: shots or divers about to land on us
    const threats = s.bul.filter(b => b.y > 110 && Math.abs(b.x + 4 - pc) < w / 2 + 10)
      .concat(s.en.filter(t => t.st !== 3 && t.y > 120 && Math.abs(t.x + 8 - pc) < w / 2 + 14).map(t => ({x: t.x + 4, y: t.y})));
    let target = null;
    const wd = s.beamw !== 255 ? s.en.find(t => t.i === s.beamw) : null;
    const holder = s.cap === 2 ? s.en.find(t => t.i === s.capw) : null;
    if (SNAREME && wd && s.beam && !s.twin) {
      const dx = wd.x + 8 - pc;
      if (dx < -1) keys.push('LEFT'); else if (dx > 1) keys.push('RIGHT');
      await hold(keys); continue;
    }
    if (SNAREME && holder && holder.st !== 3) {
      const dx = holder.x + 8 - pc;
      if (dx < -3) keys.push('LEFT'); else if (dx > 3) keys.push('RIGHT');
      if (frame % 6 < 3 && Math.abs(dx) < 8) keys.push('Z');
      await hold(keys); continue;
    }
    if (SNAREME && s.cap === 2) { await hold([]); continue; }
    if (threats.length) {
      const t = threats.reduce((a, b) => (b.y > a.y ? b : a));
      const goLeft = t.x + 4 > pc ? s.px > 20 : s.px > 188;
      keys.push(goLeft ? 'LEFT' : 'RIGHT');
    } else {
      // divers first (lowest), then the formation craft nearest in x
      const divers = s.en.filter(t => t.st !== 3 && t.y > 20 && t.y < 150);
      const pool = divers.length ? divers : s.en.filter(t => t.st === 3);
      if (pool.length) {
        target = pool.reduce((a, b) => (Math.abs(b.x + 8 - pc) < Math.abs(a.x + 8 - pc) ? b : a));
        const dx = target.x + 8 - pc;
        if (dx < -3) keys.push('LEFT'); else if (dx > 3) keys.push('RIGHT');
      }
    }
    if (frame % 6 < 3 && !(SNAREME && !s.twin)) keys.push('Z');
    await hold(keys);
  }
} finally {
  const s = await snap();
  console.log(`frames ${frame} stage ${s.stage} score ${s.score} lives ${s.lives}`);
  if (MEASURE) console.log(`play frames ${workN} avg cycles ${Math.round(workSum / workN)} max ${workMax}; top ${tops.join(' ')} (60 Hz at 1.2 MHz: 20000)`);
  await e.close();
}
