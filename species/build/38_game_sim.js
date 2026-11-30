// Game simulator (built by 38_game_sim.py): runs BEFORE the real globe-page.js.
//  1. a pretend sign-in + a fake game server inside the page (same rules as worker.js: flights that turn like a bird, worms
//     that surface on land, catches checked against the flight). Nothing reaches the live database: /hunt/* is answered
//     here, any other write to the API is refused, reads (trending stories, map tiles) go out without a sign-in.
//  2. your bird drawn with the new picture birds (one picture on a WebGL grid mesh, driven by the game's own wing pose)
//  3. a small Sim panel: pick the bird, its size, how often worms come up, reset
(() => {
  const API = 'https://daboysforumip.coldbrainarchive.workers.dev';
  const b64u = s => btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  window.SIM_TOKEN = 'sim.' + b64u(JSON.stringify({ username: 'sim-bird' })) + '.sim';
  const ls = { get: (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }, set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
  const cfg = Object.assign({ bird: (window.SIM_BIRDS[0] || {}).cat, size: 1.25, worms: 'often', real: 'rel', speed: 'real', zoom: 1.5, fold: 'under' }, ls.get('sim_cfg', {}));
  // real sizes from the species database (wingspan): 60 cm (a pigeon) = today's game size. "rel" squeezes the range (square
  // root, limited to 0.55x-1.8x so a hummingbird is still visible and an albatross still fits); "true" is to scale
  const realK = m => { const ws = m && m.wingspanCm; if (!ws || cfg.real === 'same') return 1;
    return cfg.real === 'true' ? Math.max(.3, Math.min(3, ws / 60)) : Math.max(.55, Math.min(1.8, Math.sqrt(ws / 60))); };
  const saveCfg = () => ls.set('sim_cfg', cfg);
  window.__simCfg = cfg;   // (for testing)
  const Z = window.__simZoom = +cfg.zoom || 1;   // the game's camera comes down Z times closer (read by the page once, at load)
  // each bird's own flying speed (species database estimate, km/h): a pigeon (45 km/h) flies at today's game speed;
  // limited to 0.5x-1.8x of it
  window.__simFlySpeed = () => { if (cfg.speed !== 'real') return 0; const m = window.SIM_BIRDS.find(b => b.cat === cfg.bird); return m && m.kmh ? 0.35 / Z * Math.max(.5, Math.min(1.8, m.kmh / 45)) : 0; };
  // walking speed, km/s: 0.12 for everyone ('Same'), or each bird's own land speed relative to a pigeon's
  const walkFor = () => { const m = window.SIM_BIRDS.find(b => b.cat === cfg.bird); return cfg.speed === 'real' && m && m.landKmh ? 0.12 / Z * Math.max(.35, Math.min(3, m.landKmh / 13)) : 0.12 / Z; };   // a pigeon (13 km/h estimate) walks at 0.12
  Object.defineProperty(window, '__simWalk', { get: walkFor });

  // ---------- the fake server (ported from worker.js /hunt/*) ----------
  let LAND_ROWS = null; const LAND_ROW = new Map();
  function isLand(lat, lng) {
    if (!LAND_ROWS) LAND_ROWS = window.SIM_LAND.split(';');
    const H = LAND_ROWS.length, W = 8192, y = Math.min(H - 1, Math.max(0, Math.floor((90 - lat) / 180 * H))), x = Math.min(W - 1, Math.max(0, Math.floor((((lng + 180) % 360 + 360) % 360) / 360 * W)));
    let ends = LAND_ROW.get(y);
    if (!ends) { ends = []; let at = 0; for (const r of LAND_ROWS[y].split('.')) { at += parseInt(r, 36); ends.push(at); } LAND_ROW.set(y, ends); }
    let i = 0; while (i < ends.length && ends[i] <= x) i++; return i % 2 === 1; }
  const SPEED = 0.35 / Z, REACH = 0.21 / Z, LIFE = 40000, GOLD_LIFE = 30000, NEAR = 25, R = Math.PI / 180, TURN = 120 * R;
  const wormOff = (s, u) => { const wob = 0.057 * Math.sin(u * 1.3 + s.ph); return [s.x + 0.04 * u * Math.cos(s.hd) - wob * Math.sin(s.hd), s.y + 0.04 * u * Math.sin(s.hd) + wob * Math.cos(s.hd)]; };
  const wormPlan = w => { let h = 2166136261; for (const ch of String(w.id)) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); }
    let a = h >>> 0; const rnd = () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const segs = []; let t = w.born, x = 0, y = 0;
    while (t < w.gone) { const up = 4500 + rnd() * 3500, s = { a: t, b: Math.min(w.gone, t + up), x, y, hd: rnd() * 6.2832, ph: rnd() * 6.2832 }; segs.push(s);
      const e = wormOff(s, (s.b - s.a) / 1000), jd = rnd() * 6.2832, j = 0.09 + rnd() * 0.19; x = e[0] + Math.cos(jd) * j; y = e[1] + Math.sin(jd) * j; t += up + 2500 + rnd() * 3000; }
    return segs; };
  const wormAt = (w, t) => { const segs = w._p || (w._p = wormPlan(w)), toLL = o => [w.lat + o[1] / 111.2, w.lng + o[0] / (111.2 * Math.cos(w.lat * Math.PI / 180))];
    for (const s of segs) { if (t >= s.a && t < s.b) { const ll = toLL(wormOff(s, (t - s.a) / 1000)); return { up: true, lat: ll[0], lng: ll[1] }; }
      if (t < s.a) { const ll = toLL([s.x, s.y]); return { up: false, lat: ll[0], lng: ll[1] }; } }
    return { up: false }; };
  const km = (a, b) => { const d = Math.sin((b[0] - a[0]) * R / 2) ** 2 + Math.cos(a[0] * R) * Math.cos(b[0] * R) * Math.sin((b[1] - a[1]) * R / 2) ** 2; return 12742 * Math.asin(Math.min(1, Math.sqrt(d))); };
  const fTurn = f => { if (f._T == null) { let d = ((f.b1 - f.b0) % 6.283185307) + 6.283185307; d = (d % 6.283185307); if (d > Math.PI) d -= 6.283185307; f._s = d < 0 ? -1 : 1; f._T = Math.abs(d) / TURN; } return f; };
  const fOff = (f, u) => { fTurn(f); const T = f._T, s = f._s, ut = Math.min(u, T), bt = f.b0 + s * TURN * ut; let x = 0, y = 0;
    const V = f.v || SPEED; if (T > 0) { const k = V / (s * TURN); x = k * (Math.cos(f.b0) - Math.cos(bt)); y = k * (Math.sin(bt) - Math.sin(f.b0)); }
    if (u > T) { x += V * (u - T) * Math.sin(f.b1); y += V * (u - T) * Math.cos(f.b1); }
    return [x, y, u < T ? bt : f.b1]; };
  const flyAt = (f, t) => { if (!f) return null; if (f.b0 == null || f.b1 == null) return f.to || f.from;
    const o = fOff(f, Math.max(0, Math.min(t, f.arrive) - f.depart) / 1000), la = Math.max(-84, Math.min(84, f.from[0] + o[1] / 111.2));
    return [la, ((f.from[1] + o[0] / (111.2 * Math.cos(f.from[0] * Math.PI / 180)) + 540) % 360) - 180]; };
  const headAt = (f, t) => f && f.b0 != null && f.b1 != null ? fOff(f, Math.max(0, Math.min(t, f.arrive) - f.depart) / 1000)[2] : null;
  const flyFor = T => (T + 14 / SPEED) * 1000;
  const flight = b => b && { from: [b.from_lat, b.from_lng], to: [b.to_lat, b.to_lng], b0: b.brg0 ?? null, b1: b.brg1 ?? null, depart: b.depart_at, arrive: b.arrive_at, ...(b.v ? { v: b.v } : {}) };
  const posAt = (b, t) => b ? flyAt(flight(b), t) : null;
  const homeFor = body => { const tz = String(body.tz || ''), z = window.SIM_TZ_HOME[tz] || window.SIM_TZ_HOME[window.SIM_TZ_ALIAS[tz]];
    const h = z || (Number.isFinite(+body.lat) && body.lat != null ? [+body.lat, +body.lng] : [53.35, -6.26]); return [h[0] + 0.006, h[1] + 0.004]; };
  let S = ls.get('sim_hunt', null) || { me: null, worms: [], balance: 25 };
  const save = () => ls.set('sim_hunt', { me: S.me, worms: S.worms.filter(w => w.gone_at > Date.now()), balance: S.balance });
  const segKm = b => b && b.brg0 != null ? (b.v || SPEED) * Math.max(0, Math.min(Date.now(), b.arrive_at) - b.depart_at) / 1000 : 0;
  const stats = now => { const me = S.me; if (!me) return null; const p = posAt(me, now); let tz = null, best = 1e9;
    for (const z in window.SIM_TZ_HOME) { const d = km(p, window.SIM_TZ_HOME[z]); if (d < best) { best = d; tz = z; } }
    return { flown: Math.round(((me.flown || 0) + segKm(me)) * 1000) / 1000, home: me.home_lat != null ? [me.home_lat, me.home_lng] : null, tz, cc: window.SIM_TZ_CC[tz] || null }; };
  const ring = (c, b, d) => { const la = Math.asin(Math.sin(c[0] * R) * Math.cos(d) + Math.cos(c[0] * R) * Math.sin(d) * Math.cos(b));
    return [la / R, (((c[1] * R + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(c[0] * R), Math.cos(d) - Math.sin(c[0] * R) * Math.sin(la))) / R + 540) % 360) - 180]; };
  const wOut = w => ({ id: w.id, lat: w.lat, lng: w.lng, v: w.value, born: w.born_at, gone: w.gone_at });
  function server(path, body) {
    const now = Date.now(); let me = S.me;
    if (path === '/hunt/diag') return [200, { ok: true }];
    if (path === '/hunt/state') {
      if (!me) { const h = homeFor(body); me = S.me = { from_lat: h[0], from_lng: h[1], to_lat: h[0], to_lng: h[1], depart_at: now, arrive_at: now, spawn_at: now, brg0: null, brg1: null, flown: 0, home_lat: h[0], home_lng: h[1] }; }
      const p = posAt(me, now); S.worms = S.worms.filter(w => w.gone_at > now && !w.caught);
      const around = S.worms.filter(w => km(p, [w.lat, w.lng]) < 4.3 / Z).length, dt = Math.min(10000, Math.max(0, now - (me.spawn_at || now)));
      if (around < 2 && dt > 0) {
        const d = new Date(now), y0 = Date.UTC(d.getUTCFullYear(), 0, 0), day = Math.floor((now - y0) / 864e5), hrs = d.getUTCHours() + d.getUTCMinutes() / 60;
        const g = 2 * Math.PI / 365 * (day - 1 + (hrs - 12) / 24), decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g);
        const eqt = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g)), sLng = -15 * (hrs - 12 + eqt / 60);
        const night = Math.sin(p[0] * R) * Math.sin(decl) + Math.cos(p[0] * R) * Math.cos(decl) * Math.cos((p[1] - sLng) * R) < 0;
        const mean = cfg.worms === 'live' ? (night ? 180000 : 360000) : 20000;   // the sim's "Often": about one every 20 s
        if (Math.random() < dt / mean) {
          let spot = null;
          for (let k = 0; k < 10 && !spot; k++) { const q = ring(p, Math.random() * 2 * Math.PI, (0.7 + Math.random() * 2.1) / Z / 6371);
            if (Math.abs(q[0]) < 84 && isLand(q[0], q[1]) && [0, 1, 2, 3, 4, 5].every(i => { const e = ring(q, i * Math.PI / 3, 0.5 / 6371); return isLand(e[0], e[1]); })) spot = q; }
          const gold = Math.random() < 0.06;
          if (spot) S.worms.push({ id: 'w' + now + Math.random().toString(36).slice(2, 8), lat: spot[0], lng: spot[1], value: gold ? 5 : 1, born_at: now, gone_at: now + (gold ? GOLD_LIFE : LIFE) });
        } }
      me.spawn_at = now; save();
      return [200, { now, me: flight(me), st: stats(now), balance: S.balance, birds: [], role: null, worms: S.worms.filter(w => km(p, [w.lat, w.lng]) < NEAR).map(wOut), spawned: null }]; }
    if (path === '/hunt/me' && !me && body.tz) { const h = homeFor(body); me = S.me = { from_lat: h[0], from_lng: h[1], to_lat: h[0], to_lng: h[1], depart_at: now, arrive_at: now, spawn_at: now, brg0: 0, brg1: 0, flown: 0, home_lat: h[0], home_lng: h[1] }; save(); }   // sim: your bird is waiting at home straight away (so the link can fly you down to it)
    if (path === '/hunt/me') return [200, { now, me: flight(me), st: stats(now), home: me ? null : homeFor(body), role: null, balance: S.balance }];
    if (!me) return [400, { error: 'Start the hunt first' }];
    const tapT = Number(body.t), at = Number.isFinite(tapT) && tapT <= now + 3000 && now - tapT < 10000 && tapT >= me.depart_at ? Math.round(tapT) : now;
    if (Number.isFinite(tapT) && tapT < me.depart_at && (path === '/hunt/fly' || (path === '/hunt/pause' && !body.leaving))) return [200, { now, stale: true, me: flight(me) }];
    if (path === '/hunt/pause') { const f0 = flight(me), h = headAt(f0, at) ?? me.brg1 ?? 0, p = posAt(me, at);
      me.flown = (me.flown || 0) + segKm(me); me.from_lat = me.to_lat = p[0]; me.from_lng = me.to_lng = p[1]; me.brg0 = me.brg1 = h; me.depart_at = me.arrive_at = now; delete me.v; delete me.walk; save();
      return [200, { now, me: { from: p, to: p, b0: h, b1: h, depart: now, arrive: now }, st: stats(now) }]; }
    if (path === '/hunt/fly') { const brg = +body.brg; if (!Number.isFinite(brg) || Math.abs(brg) > 100) return [400, { error: 'Bad heading' }];
      const f0 = flight(me), p = posAt(me, at), h = at < me.arrive_at ? headAt(f0, at) : null, wv = +body.walk > 0 && +body.walk < 0.3 ? +body.walk : 0;
      const fv = +body.speed > 0 && +body.speed < 1 ? +body.speed : 0;   // the bird's own flying speed
      const f = wv ? { from: p, to: p, b0: brg, b1: brg, depart: at, v: wv, arrive: at + Math.round(Math.min(20, Math.max(0, +body.dist || 0)) / wv * 1000) }   // walking: straight to the tapped spot, then stops
        : fTurn({ from: p, to: p, b0: h == null ? brg : h, b1: brg, depart: at, ...(fv ? { v: fv } : {}) });
      if (!wv) f.arrive = at + Math.round((f._T + 14 / (fv || SPEED)) * 1000);
      if (fv) f.v = fv;
      me.flown = (me.flown || 0) + segKm(me); Object.assign(me, { from_lat: p[0], from_lng: p[1], to_lat: p[0], to_lng: p[1], brg0: f.b0, brg1: f.b1, depart_at: at, arrive_at: f.arrive }); if (f.v) me.v = f.v; else delete me.v; if (wv) me.walk = 1; else delete me.walk; save();
      return [200, { now, me: { from: p, to: p, b0: f.b0, b1: f.b1, depart: at, arrive: f.arrive, ...(f.v ? { v: f.v } : {}) } }]; }
    if (path === '/hunt/eat') { if (S.balance < 1) return [409, { none: true, balance: 0 }]; S.balance--; save(); return [200, { ok: true, balance: S.balance }]; }
    if (path === '/hunt/drown') { const h = [me.home_lat, me.home_lng], b = me.brg1 ?? 0;
      Object.assign(me, { from_lat: h[0], from_lng: h[1], to_lat: h[0], to_lng: h[1], brg0: b, brg1: b, depart_at: now, arrive_at: now }); S.balance = 0; save();
      return [200, { now, me: flight(me), st: stats(now), lost: 0, balance: 0 }]; }
    if (path === '/hunt/catch') { const w = S.worms.find(x => x.id === String(body.id || ''));
      if (!w) return [404, { error: 'No worm' }];
      if (!me.walk && now < me.arrive_at) return [400, { flying: true }];   // sim rule: worms are only caught on the ground if (w.caught) return [409, { taken: true, by: null }]; if (w.gone_at < now - 1500) return [410, { gone: true }];
      const ww = { id: w.id, lat: w.lat, lng: w.lng, born: w.born_at, gone: w.gone_at }; let near = Infinity;
      for (let k = 0; k <= 20; k++) { const t = now - 2500 + k * 125, q = wormAt(ww, t); if (!q.up) continue; near = Math.min(near, km(posAt(me, t), [q.lat, q.lng])); }
      if (near > REACH) return [400, { far: true, km: Math.round(near) }];
      w.caught = true; S.balance += w.value; save(); return [200, { ok: true, value: w.value, balance: S.balance }]; }
    return [404, { error: 'Not found' }];
  }
  window.__simWormHere = (dLat = 0, dLng = 0) => { const now = Date.now(), p = posAt(S.me, now); S.worms.push({ id: 'wt' + now, lat: p[0] + dLat, lng: p[1] + dLng, value: 1, born_at: now - 500, gone_at: now + LIFE }); save(); };   // (testing)
  window.__simReset = () => { S = { me: null, worms: [], balance: 25 }; save(); try { localStorage.removeItem('pp_energy'); } catch (e) {} location.href = '/globe/?go=me'; };
  // fetch: /hunt/* answered here (after a short, phone-like delay); other writes refused; reads go out without the sign-in
  const realFetch = window.fetch.bind(window);
  window.fetch = (input, init) => {
    const url = typeof input === 'string' ? input : input.url;
    if (!url.startsWith(API)) return realFetch(input, init);
    const path = url.slice(API.length).split('?')[0], method = (init && init.method) || 'GET';
    if (path.startsWith('/hunt/')) {
      let body = {}; try { body = init && init.body ? JSON.parse(init.body) : {}; } catch (e) {}
      const [st, j] = path === '/hunt/dots' ? [200, { now: Date.now(), b: [] }] : server(path, body);
      return new Promise(r => setTimeout(() => r(new Response(JSON.stringify(j), { status: st, headers: { 'Content-Type': 'application/json' } })), 60 + Math.random() * 90)); }
    if (method !== 'GET') return Promise.resolve(new Response(JSON.stringify({ error: 'Sim: not sent' }), { status: 403, headers: { 'Content-Type': 'application/json' } }));
    const h = Object.assign({}, (init && init.headers) || {}); delete h.Authorization; return realFetch(url, Object.assign({}, init, { headers: h }));
  };
  const RealWS = window.WebSocket;   // no live connection in the sim (the page falls back to asking the fake server)
  window.WebSocket = function (u, p) { if (String(u).includes('/hunt/ws')) throw new Error('sim: no live hub'); return new RealWS(u, p); };
  window.WebSocket.prototype = RealWS.prototype; Object.assign(window.WebSocket, { CONNECTING: 0, OPEN: 1, CLOSING: 2, CLOSED: 3 });

  // ---------- the picture bird (one picture on a WebGL grid mesh) ----------
  const GS = 384, glc = document.createElement('canvas'); glc.width = glc.height = GS;
  const gl = glc.getContext('webgl', { premultipliedAlpha: true, preserveDrawingBuffer: true, alpha: true });
  const sil = document.createElement('canvas'); sil.width = sil.height = GS; const sx2 = sil.getContext('2d');
  const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  let prog, aP, aUV, aAl, pBuf, uvBuf, aBuf, iBuf;
  if (gl) {
    const sh = (t, src) => { const o = gl.createShader(t); gl.shaderSource(o, src); gl.compileShader(o); return o; };
    prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, `attribute vec2 p; attribute vec2 uv; attribute float al; varying vec2 v; varying float a; void main(){ v = uv; a = al; gl_Position = vec4(p.x / ${GS / 2}. - 1., 1. - p.y / ${GS / 2}., 0., 1.); }`));
    gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, 'precision mediump float; varying vec2 v; varying float a; uniform sampler2D t; void main(){ gl_FragColor = texture2D(t, v) * a; }'));
    gl.linkProgram(prog); gl.useProgram(prog); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    aP = gl.getAttribLocation(prog, 'p'); aUV = gl.getAttribLocation(prog, 'uv'); aAl = gl.getAttribLocation(prog, 'al');
    [aP, aUV, aAl].forEach(x => gl.enableVertexAttribArray(x)); pBuf = gl.createBuffer(); uvBuf = gl.createBuffer(); aBuf = gl.createBuffer(); iBuf = gl.createBuffer();
  }
  function makeMesh(m, img) {
    const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    const { W, H } = m, NX = 48, NY = Math.max(8, Math.round(48 * H / W)), n = (NX + 1) * (NY + 1);
    const pos = new Float32Array(n * 2), uv = new Float32Array(n * 2), wt = new Float32Array(n), wf = new Float32Array(n), side = new Int8Array(n);
    const wings = [-1, 1].map(sd => { const F = m[sd < 0 ? 'left_front' : 'right_front'], B = m[sd < 0 ? 'left_back' : 'right_back'], T = m[sd < 0 ? 'tipL' : 'tipR'];
      let nx = B[1] - F[1], ny = -(B[0] - F[0]); const nl = Math.hypot(nx, ny); nx /= nl; ny /= nl; if (nx * sd < 0) { nx = -nx; ny = -ny; }
      const el = Math.hypot(T[0] - F[0], T[1] - F[1]); return { sd, F, B, nx, ny, ex: (T[0] - F[0]) / el, ey: (T[1] - F[1]) / el, len: el }; });
    const Rr = W * .06, D = H * .07;
    for (let j = 0, v = 0; j <= NY; j++) for (let i = 0; i <= NX; i++, v++) {
      const x = i / NX * W, y = j / NY * H; pos[2 * v] = x; pos[2 * v + 1] = y; uv[2 * v] = i / NX; uv[2 * v + 1] = j / NY;
      for (const g of wings) { const u = (x - g.F[0]) * g.nx + (y - g.F[1]) * g.ny; if (u <= -Rr * .3) continue;
        const f = Math.min(1, Math.max(0, (y - g.B[1]) / Math.max(1, m.tailY - g.B[1]))), base = Math.abs(g.B[0] - m.cx), half = base + (Math.max(m.tailHalf * 1.12 + Rr * .2, base) - base) * sstep(0, .35, f);
        const inTail = sstep(0, D * .5, y - g.B[1]) * (1 - sstep(half - Rr * .2, half + Rr * .4, Math.abs(x - m.cx)));
        const w = sstep(-Rr * .3, Rr, u) * (1 - inTail);
        const inTailF = sstep(0, D * .15, y - g.B[1]) * (1 - sstep(half - Rr * .05, half + Rr * .1, Math.abs(x - m.cx)));
        const f2 = sstep(0, Rr * .25, u) * (1 - inTailF);
        if (w > wt[v] || f2 > wf[v]) { wt[v] = Math.max(wt[v], w); wf[v] = Math.max(wf[v], f2); side[v] = g.sd; } } }
    const tris = []; for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) { const a = j * (NX + 1) + i, b = a + 1, c = a + NX + 1, d = c + 1; tris.push([a, b, c], [b, d, c]); }
    const sc = t => wt[t[0]] + wt[t[1]] + wt[t[2]] + wf[t[0]] + wf[t[1]] + wf[t[2]]; tris.sort((p, q) => sc(p) - sc(q));
    // two drawing orders: wings over the back (body first) or wings under the body (wings first, body drawn over them)
    return { tex, pos, uv, wt, wf, side, wings, idx: new Uint16Array(tris.flat()), idxUnder: new Uint16Array(tris.slice().reverse().flat()), out: new Float32Array(n * 2), alpha: new Float32Array(n), n };
  }
  function drawMesh(M, ox, oy, k, P, fold) {
    const pr = { '-1': P(-1), '1': P(1) }, g = { '-1': M.wings[0], '1': M.wings[1] };
    for (let v = 0; v < M.n; v++) { let x = M.pos[2 * v], y = M.pos[2 * v + 1]; const wf = M.wf[v], w = M.wt[v] + (wf - M.wt[v]) * fold;
      M.alpha[v] = 1 - fold * sstep(0, .1, wf) * (1 - sstep(.75, .98, wf));
      if (w > 0) { const s = M.side[v], q = pr[s], G = g[s];
        const dx = x - G.F[0], dy = y - G.F[1], a = (dx * G.ex + dy * G.ey) * (1 + (q.sA - 1) * w), b = (-dx * G.ey + dy * G.ex) * (1 + (q.sB - 1) * w);
        const th = q.th * w, c = Math.cos(th), sn = Math.sin(th), ex = G.ex * c - G.ey * sn, ey = G.ex * sn + G.ey * c;
        x = G.F[0] + a * ex - b * ey; y = G.F[1] + a * ey + b * ex; }
      M.out[2 * v] = ox + x * k; M.out[2 * v + 1] = oy + y * k; }
    gl.viewport(0, 0, GS, GS); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.bindTexture(gl.TEXTURE_2D, M.tex);
    gl.bindBuffer(gl.ARRAY_BUFFER, pBuf); gl.bufferData(gl.ARRAY_BUFFER, M.out, gl.DYNAMIC_DRAW); gl.vertexAttribPointer(aP, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, aBuf); gl.bufferData(gl.ARRAY_BUFFER, M.alpha, gl.DYNAMIC_DRAW); gl.vertexAttribPointer(aAl, 1, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, uvBuf); gl.bufferData(gl.ARRAY_BUFFER, M.uv, gl.STATIC_DRAW); gl.vertexAttribPointer(aUV, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, iBuf); const I = cfg.fold === 'under' ? M.idxUnder : M.idx; gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, I, gl.STATIC_DRAW); gl.drawElements(gl.TRIANGLES, I.length, gl.UNSIGNED_SHORT, 0);
  }
  const meshes = new Map();
  const birdNow = () => { const m = window.SIM_BIRDS.find(b => b.cat === cfg.bird) || window.SIM_BIRDS[0]; if (!m || !gl) return null;
    let e = meshes.get(m.cat); if (!e) { e = { m, mesh: null }; meshes.set(m.cat, e); const im = new Image(); im.onload = () => { e.mesh = makeMesh(m, im); }; im.src = m.src; }
    return e.mesh ? e : null; };
  let foldS = 0, lastT = 0;
  // called by the game's drawBird for YOUR bird: same position, heading, size, shadow and wing pose as the drawn bird
  window.__simDraw = (c, x, y, a, s, alpha, swoop, ps) => {
    const e = birdNow(); if (!e) return false; const { m, mesh } = e;
    const tn = performance.now(), dt = Math.min(.1, lastT ? (tn - lastT) / 1000 : .016); lastT = tn;
    const span = ps.span, bk = ps.bk || 0, ab = Math.abs(bk), lift = ps.lift || 0;
    const walk = !!ps.walk, want = span < .5 ? 1 : 0; foldS += Math.sign(want - foldS) * Math.min(Math.abs(want - foldS), dt / .5);   // wings fold / open over half a second
    const fold = foldS * foldS * (3 - 2 * foldS);
    const flapA = Math.max(.45, Math.min(1, 1 - (1 - Math.min(1, span)) / .45 * .55));   // the game's span (1 down .. .55 up) -> wing length 1 .. .45
    const sweep = -.24 * lift;
    const kG = 230 / Math.max(m.W, m.H), ox = GS / 2 - m.cx * kG, oy = GS / 2 - m.midY * kG;
    drawMesh(mesh, ox, oy, kG, sd => { const G = mesh.wings[sd < 0 ? 0 : 1], a0 = Math.atan2(G.ey, G.ex);
      let d = Math.atan2(1, sd * .04) - a0; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
      const lean = sd < 0 ? (bk < 0 ? 1 - .4 * ab : 1 - .05 * ab) : (bk > 0 ? 1 - .4 * ab : 1 - .05 * ab);   // in a turn the wing it leans toward looks shorter
      return { th: -sweep * sd * (1 - fold) + d * fold, sA: 1 + (flapA * lean - 1) * (1 - fold), sB: 1 - .5 * fold }; }, fold);
    const sw = swoop || 0, k = s * 0.8 * (1 - 0.2 * sw), Ws = 54 * k * cfg.size * realK(m), f = Ws / (m.W * kG), side = GS * f;   // the drawn bird is 54 units wing tip to wing tip
    sx2.globalCompositeOperation = 'copy'; sx2.drawImage(glc, 0, 0); sx2.globalCompositeOperation = 'source-in'; sx2.fillStyle = '#000'; sx2.fillRect(0, 0, GS, GS); sx2.globalCompositeOperation = 'source-over';
    const so = (8 - 7 * sw) * s * (1 + 0.12 * lift) * cfg.size;
    c.save(); c.globalAlpha = alpha * .3; c.translate(x + so * .4, y + so); c.rotate(a + Math.PI / 2); c.drawImage(sil, -side / 2, -side / 2, side, side); c.restore();
    const wph = tn / 1000 * 2 * Math.PI * 2.6, wob = walk ? .07 * Math.sin(wph) : 0, wsc = walk ? 1 + .025 * Math.abs(Math.cos(wph)) : 1;   // walking: a waddle side to side, a little bob each step
    c.save(); c.globalAlpha = alpha; c.translate(x, y); c.rotate(a + Math.PI / 2 + wob); c.scale(wsc, wsc); c.drawImage(glc, -side / 2, -side / 2, side, side); c.restore();
    return true; };

  // your bird in its nest (user's nest photo, split at the rim): back of the nest, then the bird (side picture, legs cut
  // off), then the near wall over its lower body, so it sits down between the walls. Same size as the flying bird; the
  // nest is sized to it (bird = 55% of the nest's width). Breathes slowly, faces the way it was flying.
  const nestImgs = new Map(), img = src => { let im = nestImgs.get(src); if (!im) { im = new Image(); im.src = src; nestImgs.set(src, im); } return im.complete && im.naturalWidth ? im : null; };
  const nestGeom = (m, k) => { const kf = k / .8, w = 54 * .8 * kf * cfg.size * realK(m) * (m.bodyFrac || .5) * 1.2, NJ = window.SIM_NEST, NW = w / .55, NH = NW * NJ.H / NJ.W;
    return { w, NW, NH, left: -NJ.rim.cx * NW, top: -NH * .5 }; };
  const drawNestPart = (c, x, y, g, part, alpha) => { const im = img(window.SIM_NEST[part]); if (!im) return false;
    c.save(); c.globalAlpha = alpha; c.drawImage(im, x + g.left, y + g.top, g.NW, g.NH); c.restore(); return true; };
  const nestShadow = (c, x, y, g, alpha) => { c.save(); c.globalAlpha = alpha * .35; c.beginPath(); c.ellipse(x + 2, y + g.top + g.NH * .9, g.NW * .4, g.NH * .13, 0, 0, 7); c.fillStyle = '#000'; c.fill(); c.restore(); };
  window.__simNestPic = (c, x, y, k, alpha) => { const m = window.SIM_BIRDS.find(b => b.cat === cfg.bird) || window.SIM_BIRDS[0]; if (!window.SIM_NEST || !m) return;
    const g = nestGeom(m, k); nestShadow(c, x, y, g, alpha); drawNestPart(c, x, y, g, 'back', alpha); drawNestPart(c, x, y, g, 'front', alpha); };
  window.__simNest = (c, x, y, a, k, t, zs, alpha) => {
    const m = window.SIM_BIRDS.find(b => b.cat === cfg.bird) || window.SIM_BIRDS[0]; if (!m || !m.nest || !window.SIM_NEST) return false;
    const bird = img(m.nest.src); if (!bird || !img(window.SIM_NEST.back) || !img(window.SIM_NEST.front)) return false;
    const al = alpha == null ? 1 : alpha, g = nestGeom(m, k), w = g.w, h = w * m.nest.h / m.nest.w, br = 1 + .018 * Math.sin(t * 1.6), faceR = Math.cos(a) > 0.05;
    nestShadow(c, x, y, g, al); drawNestPart(c, x, y, g, 'back', al);
    const bottom = y + g.top + window.SIM_NEST.frontMidY * g.NH + .25 * h;   // the near wall covers about the bottom quarter
    c.save(); c.globalAlpha = al; c.translate(x, bottom); if (faceR) c.scale(-1, 1); c.scale(1, br); c.drawImage(bird, -w / 2, -h, w, h); c.restore();
    drawNestPart(c, x, y, g, 'front', al);
    return true; };

  // ---------- the Sim panel ----------
  const css = `.sim-btn{position:fixed;left:10px;top:50%;z-index:99999;font:700 12px -apple-system,system-ui,sans-serif;background:rgba(22,25,32,.92);color:#e6ecf2;border:1px solid rgba(255,255,255,.15);border-radius:10px;padding:8px 10px;letter-spacing:.04em}
.sim-nest{position:fixed;left:10px;top:calc(50% + 46px);z-index:99999;font:700 12px -apple-system,system-ui,sans-serif;background:rgba(22,25,32,.92);color:#fcd34d;border:1px solid rgba(252,211,77,.35);border-radius:10px;padding:8px 10px;display:none}
body.hunting .sim-nest{display:block}
.sim-land{top:calc(50% + 92px);color:#7dd3fc;border-color:rgba(125,211,252,.35)}
.sim-p{position:fixed;left:10px;top:max(64px,env(safe-area-inset-top));max-height:calc(100dvh - 80px);overflow-y:auto;-webkit-overflow-scrolling:touch;overscroll-behavior:contain;touch-action:pan-y;z-index:99999;width:min(300px,calc(100vw - 20px));background:#161920;color:#e6ecf2;border:1px solid rgba(255,255,255,.12);border-radius:14px;padding:10px;font:13px -apple-system,system-ui,sans-serif;display:none;box-shadow:0 8px 30px rgba(0,0,0,.5)}
.sim-p.on{display:block}.sim-p h4{margin:2px 2px 8px;font-size:12px;color:#9aa6b2;font-weight:600;text-transform:uppercase;letter-spacing:.06em}
.sim-g{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-bottom:10px}.sim-g button{background:#1f2430;border:2px solid transparent;border-radius:10px;padding:4px;color:#e6ecf2;font:600 10.5px -apple-system,system-ui,sans-serif}
.sim-g button.on{border-color:#a78bfa}.sim-g img{width:100%;height:46px;object-fit:contain;display:block}
.sim-r{display:flex;gap:6px;margin-bottom:10px}.sim-r button{flex:1;background:#1f2430;border:2px solid transparent;border-radius:9px;padding:7px 4px;color:#e6ecf2;font:600 12px -apple-system,system-ui,sans-serif}.sim-r button.on{border-color:#a78bfa}
.sim-p .note{color:#9aa6b2;font-size:11.5px;line-height:1.35;margin:2px 2px 0}`;
  const mount = () => {
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    const b = document.createElement('button'); b.className = 'sim-btn'; b.textContent = 'SIM'; document.body.appendChild(b);
    const p = document.createElement('div'); p.className = 'sim-p'; document.body.appendChild(p);
    const nb = document.createElement('button'); nb.className = 'sim-nest'; nb.textContent = 'Nest'; document.body.appendChild(nb);
    nb.onclick = () => { if (window.__simLeave) window.__simLeave(); };
    const lb = document.createElement('button'); lb.className = 'sim-nest sim-land'; lb.textContent = 'Land'; document.body.appendChild(lb);
    lb.onclick = () => { const C = window.__simCtl; if (!C) return; if (C.state().landed) C.fly(); else C.land(); setTimeout(upd, 50); };
    const upd = () => { const C = window.__simCtl; if (C) { const st = C.state(); const t = st.landed ? 'Fly' : 'Land'; if (lb.textContent !== t) lb.textContent = t; } };
    setInterval(upd, 250);
    const draw = () => {
      p.innerHTML = '<h4>Bird</h4><div class="sim-g"></div><h4>Size</h4><div class="sim-r" data-k="size"></div><h4>Real sizes</h4><div class="sim-r" data-k="real"></div><h4>Speeds</h4><div class="sim-r" data-k="speed"></div><h4>Game zoom</h4><div class="sim-r" data-k="zoom"></div><h4>Folded wings</h4><div class="sim-r" data-k="fold"></div><h4>Worms</h4><div class="sim-r" data-k="worms"></div><div class="sim-r"><button data-reset>Reset bird to home</button></div><p class="note">Test copy of the game: the server is pretend (nothing saved to Perch Posts). Your bird starts over your home city; zoom in and tap it to play. Worms can only be caught on the ground: Land, then walk to them.</p>';
      const g = p.querySelector('.sim-g');
      for (const m of window.SIM_BIRDS) { const x = document.createElement('button'); x.className = m.cat === cfg.bird ? 'on' : ''; const im = document.createElement('img'); im.src = m.src; x.append(im, document.createTextNode(m.name + (m.wingspanCm ? ' · ' + Math.round(m.wingspanCm) + ' cm' : '') + (m.kmh ? ' · fly ' + m.kmh + ' km/h' : '') + (m.landKmh ? ' · walk ' + m.landKmh : ''))); x.onclick = () => { cfg.bird = m.cat; saveCfg(); draw(); }; g.appendChild(x); }
      const opts = { size: [['Game size', 1.25], ['Bigger', 1.6], ['Big', 2]], worms: [['Often (20 s)', 'often'], ['Live rate', 'live']], real: [['Same', 'same'], ['Relative', 'rel'], ['True', 'true']], speed: [['Same', 'same'], ['Real', 'real']], zoom: [['Now (1x)', 1], ['1.5x closer', 1.5], ['2x closer', 2]], fold: [['Over back', 'over'], ['Under body', 'under']] };
      for (const r of p.querySelectorAll('[data-k]')) { const k = r.dataset.k; for (const [label, v] of opts[k]) { const x = document.createElement('button'); x.textContent = label; x.className = cfg[k] === v ? 'on' : ''; x.onclick = () => { cfg[k] = v; saveCfg(); if (k === 'zoom') { location.href = '/globe/?go=me'; return; } draw(); }; r.appendChild(x); } }
      p.querySelector('[data-reset]').onclick = () => window.__simReset();
    };
    b.onclick = () => { p.classList.toggle('on'); if (p.classList.contains('on')) draw(); };
    let swallow = 0;
    const outside = e => { if (p.classList.contains('on') && !p.contains(e.target) && e.target !== b) { p.classList.remove('on'); swallow = performance.now() + 600; e.stopPropagation(); e.preventDefault(); } };
    const eat = e => { if (performance.now() < swallow && !p.contains(e.target) && e.target !== b) { e.stopPropagation(); e.preventDefault(); } };
    for (const ev of ['pointerdown', 'touchstart', 'mousedown']) document.addEventListener(ev, outside, { capture: true, passive: false });
    for (const ev of ['pointermove', 'pointerup', 'touchmove', 'touchend', 'mouseup', 'click']) document.addEventListener(ev, eat, { capture: true, passive: false });
    for (const ev of ['pointerdown', 'pointermove', 'pointerup', 'touchstart', 'touchmove', 'touchend', 'mousedown', 'click', 'wheel']) for (const el of [b, p, nb, lb]) el.addEventListener(ev, e => e.stopPropagation(), { passive: true });
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
})();
