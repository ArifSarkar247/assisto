// meshload (mockup 05 yes, owner 24 Dec): how many people can an Assisto
// meeting carry on the CURRENT design — a full WebRTC mesh, no media server —
// WITH PROOF. Headless Chromium, one browser per simulated phone, each in its
// own network namespace (shaped weak 4G link) and CPU cgroup (phone budget),
// full mesh exactly like app/lib/calls/group_mesh_media.dart:
//   * audio Opus 32 kbit/s, in-band FEC + DTX (call_net_policy.tuneOpusSdp)
//   * video 320x240 @ 15 fps, 150 kbit/s per leg; from 5 people 80 kbit/s
//     and half resolution (backend core/logic/group_call.video_kbps)
// Measured per phone over a steady window: sent kbit/s, received video fps
// per leg, audio + video packet loss, jitter, RTT, encoder CPU limitation and
// the CPU the phone's cgroup really used. A size PASSES when EVERY phone
// meets every bar (BARS). Writes RESULT.json + RESULT.md.
//
// usage (root, CI only): node mesh_load.mjs <out_dir> [sizes=2,4,6,8,10]
// proven cap so far: 8 (run 51724486159, re-run on every release head; the cap in core/logic/group_call.py
// may never exceed RESULT.json, core.tests_meeting.MeshCapProofTests)
import { chromium } from 'playwright';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const OUT = process.argv[2] || 'meshload-out';
const SIZES = (process.argv[3] || '2,4,6,8,10').split(',').map(Number);
const NET = {
  up_kbit: Number(process.env.MESH_UP_KBIT || 1500),
  down_kbit: Number(process.env.MESH_DOWN_KBIT || 3000),
  delay_ms: Number(process.env.MESH_DELAY_MS || 40),   // one way -> RTT ~80 ms
  jitter_ms: Number(process.env.MESH_JITTER_MS || 10),
  loss_pct_per_hop: Number(process.env.MESH_LOSS_PCT || 0.5),
};
const CPU_PCT = Number(process.env.MESH_CPU_PCT || 40);  // of one runner core
const WARMUP_S = Number(process.env.MESH_WARMUP_S || 20);
const MEASURE_S = Number(process.env.MESH_MEASURE_S || 40);
const BARS = {
  audio_loss_pct_max: 3,        // Opus FEC hides ~3 % well
  audio_jitter_ms_max: 60,
  video_fps_min: 10,            // of the 15 sent; per received leg
  video_loss_pct_max: 5,
  cpu_limited_pct_max: 20,      // share of time the encoder was CPU-limited
  cpu_quota_used_pct_max: 90,   // of the phone budget
};
const MANY_PEOPLE = 5, VIDEO_KBPS = 150, VIDEO_KBPS_MANY = 80, AUDIO_KBPS = 32;

fs.mkdirSync(OUT, { recursive: true });
const here = path.dirname(new URL(import.meta.url).pathname);
const CHROME = chromium.executablePath();
const PEER_HTML = path.resolve(OUT, 'peer.html');
fs.writeFileSync(PEER_HTML, '<!doctype html><html><body></body></html>');
fs.chmodSync(OUT, 0o755);
function log(...a) { console.log(new Date().toISOString(), ...a); }

function sh(...args) { return execFileSync(args[0], args.slice(1), { encoding: 'utf8' }); }
let CUR_N = 0;
function cg(k, file) {
  try { return fs.readFileSync(`/sys/fs/cgroup/s${CUR_N}p${k}/${file}`, 'utf8'); } catch { return ''; }
}
// CPU of one phone = its browser's whole process tree (/proc), so no
// cgroup is needed (joining one made browser start-up stall at random)
const PIDS = {};
function treeUsec(root) {
  if (!root) return 0;
  const kids = {};
  const tick = {};
  for (const d of fs.readdirSync('/proc')) {
    if (!/^\d+$/.test(d)) continue;
    try {
      const st = fs.readFileSync(`/proc/${d}/stat`, 'utf8');
      const f = st.slice(st.lastIndexOf(')') + 2).split(' ');
      const ppid = Number(f[1]);
      (kids[ppid] = kids[ppid] || []).push(Number(d));
      tick[d] = Number(f[11]) + Number(f[12]);
    } catch { /* gone */ }
  }
  let sum = 0;
  const todo = [root];
  while (todo.length) {
    const p = todo.pop();
    sum += tick[p] || 0;
    for (const c of kids[p] || []) todo.push(c);
  }
  return sum * 1e6 / 100;   // USER_HZ 100 -> microseconds
}
function cpuUsec(k) {
  if (PIDS[k]) return treeUsec(PIDS[k]);
  const m = /usage_usec (\d+)/.exec(cg(k, 'cpu.stat'));
  return m ? Number(m[1]) : 0;
}
function throttled(k) {
  const m = /nr_throttled (\d+)/.exec(cg(k, 'cpu.stat'));
  return m ? Number(m[1]) : 0;
}

// runs inside each page
const PAGE = `
window.pcs = {};
window.ready = (async () => {
  window.local = await navigator.mediaDevices.getUserMedia({
    audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    video: { width: { ideal: 320 }, height: { ideal: 240 }, frameRate: { ideal: 15 } },
  });
  return true;
})();
function tuneOpus(sdp) {
  const m = /a=rtpmap:(\\d+) opus\\/48000/i.exec(sdp);
  if (!m) return sdp;
  const pt = m[1];
  const re = new RegExp('a=fmtp:' + pt + ' ([^\\\\r\\\\n]*)');
  const extra = 'maxaveragebitrate=' + (${AUDIO_KBPS} * 1000) + ';useinbandfec=1;usedtx=1';
  return re.test(sdp) ? sdp.replace(re, (all, p) => 'a=fmtp:' + pt + ' ' + p + ';' + extra)
                      : sdp.replace(m[0], m[0] + '\\r\\na=fmtp:' + pt + ' ' + extra);
}
async function gathered(pc) {
  if (pc.iceGatheringState === 'complete') return;
  await new Promise(r => {
    const t = setTimeout(r, 4000);
    pc.addEventListener('icegatheringstatechange', () => {
      if (pc.iceGatheringState === 'complete') { clearTimeout(t); r(); }
    });
  });
}
async function mk(id, kbps) {
  await window.ready;
  const pc = new RTCPeerConnection({ iceServers: [] });
  window.pcs[id] = pc;
  for (const t of window.local.getTracks()) pc.addTrack(t, window.local);
  pc.ontrack = (e) => {
    if (e.track.kind !== 'video') return;
    const v = document.createElement('video');
    v.autoplay = true; v.muted = false; v.playsInline = true;
    v.srcObject = e.streams[0] || new MediaStream([e.track]);
    document.body.appendChild(v);
  };
  pc._kbps = kbps;
  return pc;
}
async function capVideo(pc) {
  for (const s of pc.getSenders()) {
    if (!s.track || s.track.kind !== 'video') continue;
    const p = s.getParameters();
    p.encodings = p.encodings && p.encodings.length ? p.encodings : [{}];
    p.encodings[0].maxBitrate = pc._kbps * 1000;
    p.encodings[0].maxFramerate = 15;
    p.encodings[0].scaleResolutionDownBy = pc._kbps <= ${VIDEO_KBPS_MANY} ? 2.0 : 1.0;
    await s.setParameters(p);
  }
}
window.offer = async (id, kbps) => {
  const pc = await mk(id, kbps);
  const o = await pc.createOffer();
  await pc.setLocalDescription({ type: 'offer', sdp: tuneOpus(o.sdp) });
  await gathered(pc);
  return pc.localDescription.sdp;
};
window.answer = async (id, kbps, sdp) => {
  const pc = await mk(id, kbps);
  await pc.setRemoteDescription({ type: 'offer', sdp });
  const a = await pc.createAnswer();
  await pc.setLocalDescription({ type: 'answer', sdp: tuneOpus(a.sdp) });
  await gathered(pc);
  await capVideo(pc);
  return pc.localDescription.sdp;
};
window.accept = async (id, sdp) => {
  const pc = window.pcs[id];
  await pc.setRemoteDescription({ type: 'answer', sdp });
  await capVideo(pc);
};
window.states = () => Object.fromEntries(Object.entries(window.pcs)
  .map(([k, pc]) => [k, pc.connectionState]));
window.snap = async () => {
  const out = {};
  for (const [id, pc] of Object.entries(window.pcs)) {
    const r = await pc.getStats();
    const legs = { ts: performance.now() };
    r.forEach((s) => {
      if (s.type === 'outbound-rtp' && s.kind === 'video') {
        legs.v_out_bytes = s.bytesSent; legs.v_frames_enc = s.framesEncoded;
        legs.q_dur = s.qualityLimitationDurations || {};
        legs.v_out_w = s.frameWidth; legs.v_out_h = s.frameHeight;
      }
      if (s.type === 'outbound-rtp' && s.kind === 'audio') legs.a_out_bytes = s.bytesSent;
      if (s.type === 'inbound-rtp' && s.kind === 'audio') {
        legs.a_rx = s.packetsReceived; legs.a_lost = s.packetsLost; legs.a_jit = s.jitter;
        legs.a_concealed = s.concealedSamples; legs.a_samples = s.totalSamplesReceived;
      }
      if (s.type === 'inbound-rtp' && s.kind === 'video') {
        legs.v_rx = s.packetsReceived; legs.v_lost = s.packetsLost;
        legs.v_dec = s.framesDecoded; legs.v_in_bytes = s.bytesReceived;
      }
      if (s.type === 'candidate-pair' && s.nominated && s.state === 'succeeded') {
        legs.rtt = s.currentRoundTripTime;
      }
    });
    out[id] = legs;
  }
  return out;
};
`;

async function waitFor(fn, ms, what) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    if (await fn()) return true;
    await new Promise(r => setTimeout(r, 500));
  }
  throw new Error('timeout: ' + what);
}

function d(a, b, k) { return (b?.[k] ?? 0) - (a?.[k] ?? 0); }

function launchOne(wrap) {
  return chromium.launch({
    executablePath: wrap, headless: true, chromiumSandbox: false, timeout: 40000,
    args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
      '--autoplay-policy=no-user-gesture-required', '--disable-gpu',
      '--disable-features=WebRtcHideLocalIpsWithMdns',
      '--force-fieldtrials=WebRTC-Video-MinVideoBitrate/Disabled/'],
  });
}

async function runSize(n) {
  CUR_N = n;
  log(sh('bash', path.join(here, 'net.sh'), 'up', String(n), String(NET.up_kbit),
    String(NET.down_kbit), String(NET.delay_ms), String(NET.jitter_ms),
    String(NET.loss_pct_per_hop), String(CPU_PCT)));
  const kbps = n >= MANY_PEOPLE ? VIDEO_KBPS_MANY : VIDEO_KBPS;
  const browsers = [], pages = [];
  try {
    for (let k = 1; k <= n; k++) {
      log(`mesh ${n}: launching phone ${k}`);
      const wrap = path.join(OUT, `chrome${k}.sh`);
      const pidFile = path.join(OUT, `pid${k}`);
      fs.writeFileSync(wrap, `#!/bin/bash\necho $$ > ${pidFile}\n` +
        `exec ip netns exec s${n}p${k} "${CHROME}" "$@"\n`, { mode: 0o755 });
      // starting a browser inside a fresh namespace sometimes stalls at
      // random (launch, new page, goto): each phone gets 45 s, up to 3
      // logged tries, then the size fails honestly
      let got = null;
      for (let tryN = 1; tryN <= 3 && !got; tryN++) {
        let br = null;
        try {
          got = await Promise.race([
            (async () => {
              br = await launchOne(wrap);
              const ctx = await br.newContext();
              const pg = await ctx.newPage();
              pg.on('crash', () => log(`phone ${k}: page crashed`));
              await pg.goto('file://' + PEER_HTML, { waitUntil: 'domcontentloaded', timeout: 20000 });
              await pg.addScriptTag({ content: PAGE });
              const ok = await pg.evaluate(() => window.ready.then(() => 'ok', (e) => 'gum error: ' + e));
              if (ok !== 'ok') throw new Error(ok);
              return { br, pg };
            })(),
            new Promise((_, rej) => setTimeout(() => rej(new Error('stalled 45 s')), 45000)),
          ]);
        } catch (e) {
          log(`mesh ${n}: phone ${k} try ${tryN} failed: ${String(e.message).split('\n')[0]}`);
          try { if (br) await Promise.race([br.close(), new Promise(r => setTimeout(r, 5000))]); } catch { /* */ }
          try { sh('bash', '-c', `for p in $(cat /sys/fs/cgroup/s${n}p${k}/cgroup.procs); do kill -9 $p; done; true`); } catch { /* */ }
        }
      }
      if (!got) throw new Error(`phone ${k}: browser would not start (3 tries)`);
      browsers.push(got.br);
      try { PIDS[k] = Number(fs.readFileSync(pidFile, 'utf8').trim()) || 0; } catch { PIDS[k] = 0; }
      pages.push(got.pg);
      log(`mesh ${n}: phone ${k} ready`);
    }
    // full mesh: peer i offers to every j > i (one leg per pair, like the app)
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        const o = await pages[i].evaluate(([id, kb]) => window.offer(id, kb), [String(j + 1), kbps]);
        const a = await pages[j].evaluate(([id, kb, sdp]) => window.answer(id, kb, sdp), [String(i + 1), kbps, o]);
        await pages[i].evaluate(([id, sdp]) => window.accept(id, sdp), [String(j + 1), a]);
      }
    }
    log(`mesh ${n}: offers/answers done`);
    await waitFor(async () => {
      for (const pg of pages) {
        const st = await pg.evaluate(() => window.states());
        if (Object.values(st).some(s => s !== 'connected')) return false;
      }
      return true;
    }, 60000, `mesh ${n} connected`).catch(async (e) => {
      for (const [i, pg] of pages.entries()) {
        const d = await pg.evaluate(async () => {
          const out = {};
          for (const [id, pc] of Object.entries(window.pcs)) {
            const c = [];
            (await pc.getStats()).forEach((s) => {
              if (s.type === 'local-candidate' || s.type === 'remote-candidate') {
                c.push(`${s.type[0]}:${s.candidateType}:${s.address || s.ip}:${s.protocol}`);
              }
            });
            out[id] = { conn: pc.connectionState, ice: pc.iceConnectionState,
              gather: pc.iceGatheringState, cands: c };
          }
          return out;
        }).catch(() => ({}));
        log(`mesh ${n}: phone ${i + 1} ` + JSON.stringify(d));
      }
      throw e;
    });
    log(`mesh ${n}: all connected; warm-up`);
    await new Promise(r => setTimeout(r, WARMUP_S * 1000));
    const s0 = await Promise.all(pages.map(p => p.evaluate(() => window.snap())));
    const c0 = pages.map((_, i) => cpuUsec(i + 1));
    const th0 = pages.map((_, i) => throttled(i + 1));
    const t0 = Date.now();
    await new Promise(r => setTimeout(r, MEASURE_S * 1000));
    const s1 = await Promise.all(pages.map(p => p.evaluate(() => window.snap())));
    const c1 = pages.map((_, i) => cpuUsec(i + 1));
    const th1 = pages.map((_, i) => throttled(i + 1));
    const secs = (Date.now() - t0) / 1000;

    const phones = [];
    for (let i = 0; i < n; i++) {
      let upBytes = 0, worstFps = 1e9, aLost = 0, aRx = 0, vLost = 0, vRx = 0;
      let jit = 0, rtt = 0, cpuLim = 0, legs = 0, encFps = 1e9, outRes = '';
      for (const [id, a] of Object.entries(s0[i])) {
        const b = s1[i][id];
        legs++;
        upBytes += d(a, b, 'v_out_bytes') + d(a, b, 'a_out_bytes');
        encFps = Math.min(encFps, d(a, b, 'v_frames_enc') / secs);
        outRes = `${b.v_out_w || '?'}x${b.v_out_h || '?'}`;
        aLost += Math.max(0, d(a, b, 'a_lost')); aRx += d(a, b, 'a_rx');
        vLost += Math.max(0, d(a, b, 'v_lost')); vRx += d(a, b, 'v_rx');
        worstFps = Math.min(worstFps, d(a, b, 'v_dec') / secs);
        jit = Math.max(jit, (b.a_jit || 0) * 1000);
        rtt = Math.max(rtt, (b.rtt || 0) * 1000);
        const qa = a.q_dur || {}, qb = b.q_dur || {};
        const lim = ((qb.cpu || 0) - (qa.cpu || 0));
        cpuLim = Math.max(cpuLim, 100 * lim / secs);
      }
      const cpuCores = (c1[i] - c0[i]) / 1e6 / secs;
      phones.push({
        phone: i + 1, legs,
        up_kbps: Math.round(upBytes * 8 / 1000 / secs),
        up_kbps_per_leg: Math.round(upBytes * 8 / 1000 / secs / Math.max(1, legs)),
        sent_resolution: outRes,
        enc_fps_min: +encFps.toFixed(1),
        rx_video_fps_min: +worstFps.toFixed(1),
        audio_loss_pct: +(100 * aLost / Math.max(1, aLost + aRx)).toFixed(2),
        video_loss_pct: +(100 * vLost / Math.max(1, vLost + vRx)).toFixed(2),
        audio_jitter_ms: +jit.toFixed(1),
        rtt_ms: +rtt.toFixed(0),
        enc_cpu_limited_pct: +cpuLim.toFixed(1),
        cpu_cores: +cpuCores.toFixed(3),
        cpu_quota_used_pct: +(100 * cpuCores / (CPU_PCT / 100)).toFixed(1),
        throttled_periods: th1[i] - th0[i],
      });
    }
    const fails = [];
    for (const p of phones) {
      const f = (ok, what) => { if (!ok) fails.push(`phone ${p.phone}: ${what}`); };
      f(p.audio_loss_pct <= BARS.audio_loss_pct_max, `audio loss ${p.audio_loss_pct}%`);
      f(p.audio_jitter_ms <= BARS.audio_jitter_ms_max, `audio jitter ${p.audio_jitter_ms} ms`);
      f(p.rx_video_fps_min >= BARS.video_fps_min, `received video ${p.rx_video_fps_min} fps`);
      f(p.video_loss_pct <= BARS.video_loss_pct_max, `video loss ${p.video_loss_pct}%`);
      f(p.enc_cpu_limited_pct <= BARS.cpu_limited_pct_max, `encoder CPU-limited ${p.enc_cpu_limited_pct}%`);
      f(p.cpu_quota_used_pct <= BARS.cpu_quota_used_pct_max, `CPU ${p.cpu_quota_used_pct}% of the phone budget`);
    }
    let runnerCpu = '';
    try { runnerCpu = sh('bash', '-c', "cat /proc/loadavg"); } catch { /* */ }
    return { people: n, video_kbps_per_leg: kbps, pass: fails.length === 0, fails,
      phones, measure_s: +secs.toFixed(1), runner_loadavg: runnerCpu.trim() };
  } finally {
    for (const b of browsers) { try { await b.close(); } catch { /* */ } }
    try { sh('bash', path.join(here, 'net.sh'), 'down', String(n)); } catch { /* */ }
  }
}

const results = [];
for (const n of SIZES) {
  let r;
  log(`mesh ${n}: start`);
  try {
    let timer;
    r = await Promise.race([
      runSize(n),
      new Promise((_, rej) => { timer = setTimeout(() => rej(new Error('size timed out after 6 min')), 6 * 60 * 1000); }),
    ]);
    clearTimeout(timer);
  } catch (e) {
    r = { people: n, pass: false, fails: [`setup: ${e.message}`], phones: [] };
    try { sh('bash', path.join(here, 'net.sh'), 'down', String(n)); } catch { /* */ }
  }
  results.push(r);
  console.log(`mesh ${n}: ${r.pass ? 'PASS' : 'FAIL'} ${r.fails.slice(0, 4).join('; ')}`);
}
// proven cap: the largest size that passed with every smaller size passing
let proven = 0;
for (const r of [...results].sort((a, b) => a.people - b.people)) {
  if (!r.pass) break;
  proven = r.people;
}
const out = {
  tool: 'tools/meshload/mesh_load.mjs', when: new Date().toISOString(),
  run: process.env.GITHUB_RUN_ID || '', sha: process.env.GITHUB_SHA || '',
  runner: { cpus: (await import('node:os')).cpus().length,
    model: (await import('node:os')).cpus()[0]?.model || '' },
  net: NET, phone_cpu_budget_pct_of_runner_core: CPU_PCT, bars: BARS,
  warmup_s: WARMUP_S, sizes: SIZES, proven_cap: proven, results,
};
fs.writeFileSync(path.join(OUT, 'RESULT.json'), JSON.stringify(out, null, 2));
const md = [`# Meeting mesh load test — proven cap: ${proven} people`, '',
  `Network per phone: up ${NET.up_kbit} kbit/s, down ${NET.down_kbit} kbit/s, ` +
  `RTT ~${NET.delay_ms * 2} ms ±${NET.jitter_ms}, loss ${NET.loss_pct_per_hop}% per hop; ` +
  `phone CPU budget ${CPU_PCT}% of one runner core.`, '',
  '| people | pass | video kbit/s/leg | max up kbit/s | min rx fps | max audio loss % | max video loss % | max jitter ms | max CPU-limited % | max CPU % of budget |',
  '|---|---|---|---|---|---|---|---|---|---|'];
for (const r of results) {
  const ph = r.phones || [];
  const mx = (k) => ph.length ? Math.max(...ph.map(p => p[k])) : '-';
  const mn = (k) => ph.length ? Math.min(...ph.map(p => p[k])) : '-';
  md.push(`| ${r.people} | ${r.pass ? 'PASS' : 'FAIL'} | ${r.video_kbps_per_leg ?? '-'} | ${mx('up_kbps')} | ${mn('rx_video_fps_min')} | ${mx('audio_loss_pct')} | ${mx('video_loss_pct')} | ${mx('audio_jitter_ms')} | ${mx('enc_cpu_limited_pct')} | ${mx('cpu_quota_used_pct')} |`);
}
for (const r of results) if (!r.pass) md.push('', `**${r.people} people failed:** ${r.fails.join('; ')}`);
fs.writeFileSync(path.join(OUT, 'RESULT.md'), md.join('\n') + '\n');
console.log(md.join('\n'));
process.exit(0);
