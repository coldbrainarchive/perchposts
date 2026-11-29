// Side-view / face-on bird drawing from the photo-built category parts (species/out/group_drawings.json),
// stretched by each species' own proportions (species/out/species_shape.json: t tail, b bill length, d bill depth, l legs, w wing).
// drawBird(ctx, d, W, H, f, col) — d = category parts, f = species factors (all 1 = the category drawing), col = colours.
const BIRD_COL = { body: "#8c7b66", wing: "#6c5d4c", beak: "#3d3833", legs: "#857668", disc: "#d2b894", iris: "#f2b51c" };
function smoothPath(pts, p = new Path2D()) {   // centripetal Catmull-Rom: one smooth closed curve, no cusps
  const n = pts.length, D = (a, b) => Math.max(1e-6, Math.sqrt(Math.hypot(b[0] - a[0], b[1] - a[1]))); p.moveTo(pts[0][0], pts[0][1]);
  for (let i = 0; i < n; i++) { const p0 = pts[(i - 1 + n) % n], p1 = pts[i], p2 = pts[(i + 1) % n], p3 = pts[(i + 2) % n];
    const d1 = D(p0, p1), d2 = D(p1, p2), d3 = D(p2, p3);
    const b1 = [0, 1].map(j => (d1 * d1 * p2[j] - d2 * d2 * p0[j] + (2 * d1 * d1 + 3 * d1 * d2 + d2 * d2) * p1[j]) / (3 * d1 * (d1 + d2)));
    const b2 = [0, 1].map(j => (d3 * d3 * p1[j] - d2 * d2 * p3[j] + (2 * d3 * d3 + 3 * d3 * d2 + d2 * d2) * p2[j]) / (3 * d3 * (d3 + d2)));
    p.bezierCurveTo(b1[0], b1[1], b2[0], b2[1], p2[0], p2[1]); }
  p.closePath(); return p; }
const _hex = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)), _dk = (c, k) => "rgb(" + _hex(c).map(v => Math.round(v * (1 - k))).join(",") + ")";
const _inside = (poly, q) => { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const a = poly[i], b = poly[j]; if ((a[1] > q[1]) !== (b[1] > q[1]) && q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; };
const _area = pts => pts.reduce((s, p, i) => { const q = pts[(i + 1) % pts.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0);
// the species' parts: category points moved by its factors
function birdParts(d, f = {}) {
  const F = k => f[k] || 1, along = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k];
  const p = { ...d };
  if (d.view !== "side") return p;
  p.beak = { ...d.beak, tip: along(d.beak.base, d.beak.tip, f.bt === "shoe" ? 1.25 : F("b")), depth: d.beak.depth * F("d") };
  p.beak.bt = f.bt || "cone"; p.beak.bc = f.bc || 0;
  if (p.beak.bt === "pouch") { const b = p.beak.base, L = Math.hypot(p.beak.tip[0] - b[0], p.beak.tip[1] - b[1]), a = Math.min(Math.atan2(p.beak.tip[1] - b[1], p.beak.tip[0] - b[0]), .55); p.beak.tip = [b[0] + Math.cos(a) * L, b[1] + Math.sin(a) * L]; }   // pelicans: bill held out (~30 deg), the pouch hangs free of the neck
  if (d.neck_pinch && d.pts && d.pts.nape && d.pts.throat && d.pts.back && d.pts.breast) {   // thin the neck so the head stands out (pelicans)
    const P = d.pts, A0 = [(P.nape[0] + P.throat[0]) / 2, (P.nape[1] + P.throat[1]) / 2], A1 = [(P.back[0] + P.breast[0]) / 2, (P.back[1] + P.breast[1]) / 2], L = Math.hypot(A1[0] - A0[0], A1[1] - A0[1]) || 1, u = [(A1[0] - A0[0]) / L, (A1[1] - A0[1]) / L], n = [-u[1], u[0]];
    p.outline = p.outline.map(q => { const t = ((q[0] - A0[0]) * u[0] + (q[1] - A0[1]) * u[1]) / L, c = (q[0] - A0[0]) * n[0] + (q[1] - A0[1]) * n[1]; if (t <= 0 || t >= 1) return q;
      const k = 1 - (1 - d.neck_pinch) * Math.sin(Math.PI * t), dc = c * k - c; return [q[0] + n[0] * dc, q[1] + n[1] * dc]; }); }
  if (f.tt === "none" && !d.exact) p.tail = null;   // ratites: no tail at all
  if (d.tail && f.tt !== "none" && !d.exact) { let tip = along(d.tail.base, d.tail.tip, F("t"));
    { const L = Math.hypot(tip[0] - d.tail.base[0], tip[1] - d.tail.base[1]), Lmin = 14 + Math.max(10, d.tail.ew * 1.2);   // very short tails (bateleur) still show a stub past the body
      if (L < Lmin) tip = along(d.tail.base, d.tail.tip, Lmin / Math.hypot(d.tail.tip[0] - d.tail.base[0], d.tail.tip[1] - d.tail.base[1])); }
    if (f.tailShift) { const dy = d.tail.bw * f.tailShift; tip = [tip[0], tip[1] + dy]; p.tailShiftDy = dy; }
    if (f.tailRot) { const v = [tip[0] - d.tail.base[0], tip[1] - d.tail.base[1]], c = Math.cos(f.tailRot), sn = Math.sin(f.tailRot); tip = [d.tail.base[0] + v[0] * c - v[1] * sn, d.tail.base[1] + v[0] * sn + v[1] * c]; }   // tail angle tweak (radians, + = clockwise on screen)
    if (f.tt === "cocked") { const v = [tip[0] - d.tail.base[0], tip[1] - d.tail.base[1]], L = Math.hypot(...v), w = [v[0] / L, v[1] / L - 1.4], m = Math.hypot(...w); tip = [d.tail.base[0] + w[0] / m * L, d.tail.base[1] + w[1] / m * L]; }   // wrens: tail cocked up
    let ew = d.tail.ew * Math.sqrt(F("t")) * (f.tt === "fan" ? 1.5 : 1);
    if (!["fork", "wedge", "streamers", "racket"].includes(f.tt)) ew = Math.max(ew, Math.hypot(tip[0] - d.tail.base[0], tip[1] - d.tail.base[1]) * .16);   // long slim tails stay feathery, not a stick
    if (f.tt === "fork") ew = Math.max(ew, Math.hypot(tip[0] - d.tail.base[0], tip[1] - d.tail.base[1]) * (.1 + (f.tf || 0) * .3));   // forked tails spread wide enough to show the V
    p.tail = { ...d.tail, base: p.tailShiftDy ? [d.tail.base[0], d.tail.base[1] + p.tailShiftDy] : d.tail.base, tip, ew, tt: f.tt || "round", tf: f.tf || 0 }; }
  if (d.legs) p.legs = [d.legs[0], along(d.legs[0], d.legs[1], F("l"))];
  if (d.view === "side" && f.stretchBody && d.eye) { const ey = d.eye[1] + (d.eye_r || 3) * 3;   // a longer body: everything below the head stretched down
    p.outline = p.outline.map(q => q[1] > ey ? [q[0], ey + (q[1] - ey) * f.stretchBody] : q);
    if (p.wing) p.wing = p.wing.map(q => q[1] > ey ? [q[0], ey + (q[1] - ey) * f.stretchBody] : q);
    if (p.legs) p.legs = p.legs.map(q => [q[0], ey + (q[1] - ey) * f.stretchBody]);
    if (d.pts) { p.pts = {}; for (const k in d.pts) p.pts[k] = d.pts[k][1] > ey ? [d.pts[k][0], ey + (d.pts[k][1] - ey) * f.stretchBody] : d.pts[k]; } }
  if (d.view === "side" && f.smoothRump && d.tail) { const b = d.tail.base, R0 = d.tail.bw * 1.4; let o = p.outline;
    for (let it = 0; it < 6; it++) o = o.map((q, i) => Math.hypot(q[0] - b[0], q[1] - b[1]) > R0 ? q : [(o[(i - 1 + o.length) % o.length][0] + 2 * q[0] + o[(i + 1) % o.length][0]) / 4, (o[(i - 1 + o.length) % o.length][1] + 2 * q[1] + o[(i + 1) % o.length][1]) / 4]);
    p.outline = o; }
  if (d.view === "side" && f.landBody) {   // BATCH 2b: waterbirds out of the water - the cut-off underside becomes a full, round belly
    const ys = p.outline.map(q => q[1]), top = Math.min(...ys), bot = Math.max(...ys), bodyH = bot - top, P = d.pts || {};
    const yCut = bot - bodyH * .1, low = p.outline.filter(q => q[1] > yCut), x0 = Math.min(...low.map(q => q[0])), x1 = Math.max(...low.map(q => q[0]));
    const cx = (x0 + x1) / 2, rx = (x1 - x0) / 2 + bodyH * .25, depth = bodyH * f.landBody, xb = P.belly ? P.belly[0] : cx;
    p.outline = p.outline.map(q => { if (q[1] < yCut - bodyH * .25) return q; const u = (q[0] - (cx + xb) / 2) / rx; if (Math.abs(u) >= 1) return q;
      const sag = depth * Math.sqrt(1 - u * u) * Math.min(1, (q[1] - (yCut - bodyH * .25)) / (bodyH * .35)); return [q[0], q[1] + sag]; });
  }
  if (d.view === "side") {   // BATCH 2 leg settings (per category, from the user's notes)
    const ys = p.outline.map(q => q[1]), top = Math.min(...ys), bot = Math.max(...ys), bodyH = bot - top;
    const bottomAt = x => { let y = -1e9; for (let i = 0, j = p.outline.length - 1; i < p.outline.length; j = i++) { const a = p.outline[i], b = p.outline[j]; if ((a[0] - x) * (b[0] - x) <= 0 && a[0] !== b[0]) y = Math.max(y, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])); } return y > -1e9 ? y : bot; };
    if (f.addLegs && !p.legs) { const P = d.pts || {}, xs = p.outline.map(q => q[0]), len = Math.max(...xs) - Math.min(...xs), bx = (P.belly || [Math.min(...xs) + len * .55])[0] + len * (f.addLegs.dx || 0), by = bottomAt(bx);
      p.legs = [[bx, by - 4], [bx + 2, by + bodyH * (f.addLegs.len || .25)]]; }
    if (p.legs && f.legMin) { const by = bottomAt(p.legs[1][0]), need = by + bodyH * f.legMin; if (p.legs[1][1] < need) p.legs = [p.legs[0], [p.legs[1][0], need]]; }
    if (p.legs && f.legAttach) { const by = bottomAt(p.legs[0][0]); if (p.legs[0][1] > by - 5) p.legs = [[p.legs[0][0], by - 6], p.legs[1]]; }
    if (f.backShrink && d.pts && d.pts.back && d.pts.belly && d.pts.nape) { const cy = (d.pts.back[1] + d.pts.belly[1]) / 2, nx = d.pts.nape[0] - 4;   // a smaller back: the top of the body behind the head comes down
      p.outline = p.outline.map(q => q[0] < nx && q[1] < cy ? [q[0], cy + (q[1] - cy) * f.backShrink] : q); }
  }
  if (d.wing) { const s = d.wing[0]; p.wing = d.wing.map(q => along(s, q, F("w"))); }
  return p;
}
// the tail as its own feather bundle (drawn BEHIND the body, the wing may lie over it): it leaves the rump fairly wide, settles
// to an even width and keeps it to the end (feathers spread a little there), end shaped by type. Never a cone or a stub.
function tailShape(t, sign) {
  const L0 = Math.hypot(t.tip[0] - t.base[0], t.tip[1] - t.base[1]) || 1, u = [(t.tip[0] - t.base[0]) / L0, (t.tip[1] - t.base[1]) / L0], n = [-u[1], u[0]];
  const L = (t.tt === "streamers" || t.tt === "racket") ? L0 * (1 - t.tf) : L0, P = (a, c) => [t.base[0] + u[0] * a + n[0] * c, t.base[1] + u[1] * a + n[1] * c];
  const wm = Math.min(Math.max(t.ew, L * .26), L * .38, t.bw * .85) / 2, we = wm * (t.tt === "fan" ? 1.6 : 1.15), w0 = Math.max(wm, t.bw * .46), a0 = -Math.min(t.bw * .6, L * .4);
  const endD = t.tt === "wedge" ? 0 : t.tt === "fork" ? 0 : we * .5, endAt = L - endD, N = 16, top = [], bot = [];
  const half = s => { let w = s < .45 ? w0 + (wm - w0) * (1 - Math.cos(Math.PI * s / .45)) / 2 : wm + (we - wm) * (s - .45) / .55; if (t.tt === "wedge") w *= 1 - .72 * Math.pow(s, 2); return w; };
  for (let i = 0; i <= N; i++) { const s = i / N, a = a0 + (endAt - a0) * s; top.push(P(a, half(s))); bot.push(P(a, -half(s))); }
  const pts = [...top], e = half(1);
  if (t.tt === "fork") pts.push(P(L - Math.max(e * 1.4, L * t.tf), 0));   // the V of a forked tail
  else if (t.tt === "wedge") pts.push(P(L + 2, 0));
  else for (let k = 1; k < 6; k++) { const th = Math.PI / 2 - k * Math.PI / 6; pts.push(P(endAt + Math.cos(th) * endD, Math.sin(th) * e)); }   // flattish rounded end
  pts.push(...bot.reverse());
  return Math.sign(_area(pts)) === sign ? pts : pts.reverse();
}
function tailPts(t, sign) {   // tail outline (full at the body, slimmer shaft, end shaped by type), wound the same way as the body
  const L0 = Math.hypot(t.tip[0] - t.base[0], t.tip[1] - t.base[1]) || 1, u = [(t.tip[0] - t.base[0]) / L0, (t.tip[1] - t.base[1]) / L0], n = [-u[1], u[0]];
  const L = (t.tt === "streamers" || t.tt === "racket") ? L0 * (1 - t.tf) : L0;   // streamers: a normal tail plus long thin feathers past it
  const P = (a, c) => [t.base[0] + u[0] * a + n[0] * c, t.base[1] + u[1] * a + n[1] * c], top = [], bot = [];
  const half = s => { let w = t.ew / 2 + (t.bw / 2 - t.ew / 2) * Math.pow(1 - s, 2.2); if (t.tt === "wedge") w *= 1 - Math.pow(s, 2.5) * .92; if (t.tt === "fan") w = Math.max(w, t.ew / 2 * (.6 + .5 * s)); return w; };
  const endAt = t.tt === "wedge" ? L : L - t.ew * .3, N = 14;
  for (let i = 0; i <= N; i++) { const s = i / N, a = -6 + (endAt + 6) * s; top.push(P(a, half(s))); bot.push(P(a, -half(s))); }
  const pts = [...top];
  if (t.tt === "fork") { const w = half(1); pts.push(P(L, w * .55), P(L - Math.max(t.ew, L * t.tf), 0), P(L, -w * .55)); }   // the V of a forked tail
  else if (t.tt === "wedge") pts.push(P(L + 1, 0));
  else for (let a = 1; a < 6; a++) { const th = Math.PI / 2 - a * Math.PI / 6; pts.push(P(endAt + Math.cos(th) * half(1) * .9, Math.sin(th) * half(1))); }   // rounded end
  pts.push(...bot.reverse());
  return Math.sign(_area(pts)) === sign ? pts : pts.reverse();
}
function beakPath(b, t, depth, bt, bc) {   // bill by type: cone (straight or curved), hook, parrot, duck, spatula, bent (flamingo), pouch (pelican)
  const L = Math.hypot(t[0] - b[0], t[1] - b[1]) || 1, u = [(t[0] - b[0]) / L, (t[1] - b[1]) / L], n = [-u[1], u[0]];
  const curve = bt === "parrot" ? .28 : bt === "hook" ? .06 : bt === "shoe" ? .1 : bc;
  // flamingos: the bill leaves the face pointing FORWARD, then bends DOWN about halfway to reach the tip
  const ang = Math.atan2(u[1], u[0]), fwd = [Math.cos(ang - .75), Math.sin(ang - .75)], K = [b[0] + fwd[0] * L * .48, b[1] + fwd[1] * L * .48];
  const C = (s, off) => { if (bt === "bent") { let q, d; if (s <= .48) { q = [b[0] + fwd[0] * L * s, b[1] + fwd[1] * L * s]; d = fwd; } else { const k = (s - .48) / .52; q = [K[0] + (t[0] - K[0]) * k, K[1] + (t[1] - K[1]) * k]; d = [(t[0] - K[0]), (t[1] - K[1])]; const m = Math.hypot(...d) || 1; d = [d[0] / m, d[1] / m]; }
      return [q[0] - d[1] * off, q[1] + d[0] * off]; }
    const drop = curve * L * s * s; return [b[0] + u[0] * L * s + n[0] * (drop + off), b[1] + u[1] * L * s + n[1] * (drop + off)]; };
  const h = bt === "pouch" ? L * .1 : bt === "shoe" ? Math.max(depth, L * .62) : bt === "duck" ? Math.max(depth, L * .42) : bt === "spatula" ? Math.max(depth, L * .12) : Math.max(Math.min(depth, L * (bt === "parrot" ? 1.6 : 1.1)), L * .09, 2.4);   // never hair-thin   // pelicans: sized by the bill's length (the upper bill is thin)
  const back = Math.min(.6, Math.max(h * 1.2, 8) / L);   // the bill starts a little INSIDE the head so it always joins the face
  const th = s => bt === "shoe" ? h * (1 - .35 * s) : bt === "duck" ? h * (.62 - .12 * s) : bt === "spatula" ? h * (s < .55 ? .7 - .55 * s : .4 + (s - .55) * 1.1) : bt === "bent" ? h * (1.15 - .75 * s) : bt === "pouch" ? h * .32
    : bt === "parrot" ? h * (1 - .7 * s) : bt === "hook" ? h * (1 - .55 * s) : h * (1 - .86 * s);
  const N = 16, top = [], bot = [], lowEnd = bt === "parrot" ? .62 : bt === "hook" || bt === "shoe" ? .9 : 1;
  for (let i = 0; i <= N; i++) { const s = i / N; top.push(C(s, -th(s) / 2)); if (s <= lowEnd + 1e-6) bot.push(C(s, bt === "pouch" ? th(s) / 2 + h * 2.2 * Math.pow(Math.sin(Math.PI * Math.min(1, s / .92)), 1.1) : th(s) / 2)); }
  const p = new Path2D(); p.moveTo(...C(-back, -th(0) / 2)); top.forEach(q => p.lineTo(...q));
  if (bt === "pouch") { const e = th(1); p.quadraticCurveTo(...C(1.03, 0), ...C(1, e / 2 + h * .25)); }   // the small hook at the tip
  else if (bt === "hook" || bt === "parrot" || bt === "shoe") { const e = th(1); p.quadraticCurveTo(...C(1.05, e * .2), ...C(.98, e / 2 + h * (bt === "parrot" ? .32 : .2))); }   // the hooked tip
  else if (bt === "duck" || bt === "spatula") { const e = th(1); for (let a = 1; a < 8; a++) { const t = -Math.PI / 2 + a * Math.PI / 8; p.lineTo(...C(1 + Math.cos(t) * e * .5 / L, Math.sin(t) * e / 2)); } }   // fully rounded end
  for (let i = bot.length - 1; i >= 0; i--) p.lineTo(...bot[i]);
  p.lineTo(...C(-back, th(0) / 2)); p.closePath(); return p;
}
// the tail as part of the ONE outline: the rump section of the body outline is replaced by the tail's edges, which leave
// the body a little in front of the tail base and taper smoothly to the end — so back and belly flow into the tail, no notch
function mergeTail(out, t) {
  const b = t.base, L0 = Math.hypot(t.tip[0] - b[0], t.tip[1] - b[1]) || 1, u = [(t.tip[0] - b[0]) / L0, (t.tip[1] - b[1]) / L0], n = [-u[1], u[0]];
  const rel = q => [(q[0] - b[0]) * u[0] + (q[1] - b[1]) * u[1], (q[0] - b[0]) * n[0] + (q[1] - b[1]) * n[1]], abs = (a, c) => [b[0] + u[0] * a + n[0] * c, b[1] + u[1] * a + n[1] * c];
  const A = Math.max(8, t.bw * .55), N = out.length, flags = out.map(q => { const [a, c] = rel(q); return a > -A && Math.abs(c) < t.bw * 1.3; });
  let best = null;   // the longest run of rump points
  for (let i = 0; i < N; i++) if (flags[i] && !flags[(i - 1 + N) % N]) { let e = i, len = 1; while (flags[(e + 1) % N] && len < N) { e = (e + 1) % N; len++; } if (!best || len > best.len) best = { s: i, e, len }; }
  if (!best || best.len >= N - 3) return null;
  const P1 = out[(best.s - 1 + N) % N], P2 = out[(best.e + 1) % N], [a1, c1] = rel(P1), [a2, c2] = rel(P2);
  if (Math.sign(c1) === Math.sign(c2)) return null;
  const L = (t.tt === "streamers" || t.tt === "racket") ? L0 * (1 - t.tf) : L0, endAt = t.tt === "wedge" ? L : L - t.ew * .3, M = 12;
  const half = (s, w0) => { const k = (1 - Math.cos(Math.PI * Math.min(1, s * 1.15))) / 2; let w = w0 + (t.ew / 2 - w0) * k;   // eases from the body's width to the tail's
    if (t.tt === "wedge") w *= 1 - Math.pow(s, 3) * .92; if (t.tt === "fan") w = Math.max(w, t.ew / 2 * (.6 + .5 * s)); return w; };
  const side = (a0, c0, sg, rev) => { const pts = []; for (let k = 1; k <= M; k++) { const s = k / M; pts.push(abs(a0 + (endAt - a0) * s, sg * half(s, Math.abs(c0)))); } return rev ? pts.reverse() : pts; };
  const s1 = Math.sign(c1), s2 = Math.sign(c2), end = [], we = half(1, Math.abs(c1));
  if (t.tt === "fork") end.push(abs(L, s1 * we * .55), abs(L - Math.max(t.ew, L * t.tf), 0), abs(L, s2 * we * .55));
  else if (t.tt === "wedge") end.push(abs(L + 1, 0));
  else for (let k = 1; k < 6; k++) { const th = s1 * (Math.PI / 2 - k * Math.PI / 6); end.push(abs(endAt + Math.cos(th) * we * .9, Math.sin(th) * we)); }
  const tail = [...side(a1, c1, s1, false), ...end, ...side(a2, c2, s2, true)], res = [];
  for (let i = (best.e + 1) % N; ; i = (i + 1) % N) { res.push(out[i]); if (i === (best.s - 1 + N) % N) break; }   // P2 ... round the body ... P1
  return [...res, ...tail];
}
// BATCH 1b (user: "don't change the body to fan the tail out"): EXACTLY the base tail join (same rump, same taper), only
// the last stretch of the tail flares into a fan of notched feather tips instead of ending in a round lump.
function mergeTailTip(out, t) {
  const b = t.base, L0 = Math.hypot(t.tip[0] - b[0], t.tip[1] - b[1]) || 1, u = [(t.tip[0] - b[0]) / L0, (t.tip[1] - b[1]) / L0], n = [-u[1], u[0]];
  const rel = q => [(q[0] - b[0]) * u[0] + (q[1] - b[1]) * u[1], (q[0] - b[0]) * n[0] + (q[1] - b[1]) * n[1]], abs = (a, c) => [b[0] + u[0] * a + n[0] * c, b[1] + u[1] * a + n[1] * c];
  const A = Math.max(8, t.bw * .55), N = out.length, flags = out.map(q => { const [a, c] = rel(q); return a > -A && Math.abs(c) < t.bw * 1.3; });
  let best = null;   // the longest run of rump points
  for (let i = 0; i < N; i++) if (flags[i] && !flags[(i - 1 + N) % N]) { let e = i, len = 1; while (flags[(e + 1) % N] && len < N) { e = (e + 1) % N; len++; } if (!best || len > best.len) best = { s: i, e, len }; }
  if (!best || best.len >= N - 3) return null;
  const P1 = out[(best.s - 1 + N) % N], P2 = out[(best.e + 1) % N], [a1, c1] = rel(P1), [a2, c2] = rel(P2);
  if (Math.sign(c1) === Math.sign(c2)) return null;
  const L = (t.tt === "streamers" || t.tt === "racket") ? L0 * (1 - t.tf) : L0, M = 16;
  const F0 = .6, we = Math.max(t.ew / 2 * (t.tt === "fan" ? 1.9 : 1.6), L * .12);
  const baseHalf = (s, w0) => { const k = (1 - Math.cos(Math.PI * Math.min(1, s * 1.15))) / 2; return w0 + (t.ew / 2 - w0) * k; };   // the base taper, unchanged
  const half = (s, w0) => { let w = baseHalf(s, w0);
    if (t.tt === "wedge") return w * (1 - Math.pow(s, 3) * .85);
    if (t.tt !== "fork" && s > F0) { const wb = baseHalf(F0, w0); w = Math.max(w, wb + (we - wb) * Math.pow((s - F0) / (1 - F0), 1.3)); }   // only the tip spreads
    return w; };
  const side = (a0, c0, sg, rev) => { const pts = []; for (let k = 1; k <= M; k++) { const s = k / M; pts.push(abs(a0 + ((t.tt === "wedge" ? L : L - Math.max(t.ew / 2 * 1.6, L * .12) * .22) - a0) * s, sg * half(s, Math.abs(c0)))); } return rev ? pts.reverse() : pts; };
  const s1 = Math.sign(c1), s2 = Math.sign(c2), end = [], W1 = half(1, Math.abs(c1));
  if (t.tt === "fork") end.push(abs(L, s1 * W1 * .7), abs(L - Math.max(t.ew, L * t.tf), 0), abs(L, s2 * W1 * .7));
  else if (t.tt === "wedge") end.push(abs(L + 1, 0));
  else { const K = 7; for (let k = 0; k <= 2 * K; k++) { const c = s1 * W1 * (1 - k / K), tip = k % 2 === 1; end.push(abs(L - W1 * .22 * Math.pow(c / W1, 2) - (tip ? 0 : W1 * .14), c * .98)); } }   // fanned end: feather tips, small notches between
  const tail = [...side(a1, c1, s1, false), ...end, ...side(a2, c2, s2, true)], res = [];
  for (let i = (best.e + 1) % N; ; i = (i + 1) % N) { res.push(out[i]); if (i === (best.s - 1 + N) % N) break; }   // P2 ... round the body ... P1
  return [...res, ...tail];
}

function roundRump(out, t) {
  const b = t.base, L0 = Math.hypot(t.tip[0] - b[0], t.tip[1] - b[1]) || 1, u = [(t.tip[0] - b[0]) / L0, (t.tip[1] - b[1]) / L0], n = [-u[1], u[0]];
  const rel = q => [(q[0] - b[0]) * u[0] + (q[1] - b[1]) * u[1], (q[0] - b[0]) * n[0] + (q[1] - b[1]) * n[1]], abs = (a, c) => [b[0] + u[0] * a + n[0] * c, b[1] + u[1] * a + n[1] * c];
  const A = Math.max(8, t.bw * .55), N = out.length, flags = out.map(q => { const [a, c] = rel(q); return a > -A && Math.abs(c) < t.bw * 1.3; });
  let best = null; for (let i = 0; i < N; i++) if (flags[i] && !flags[(i - 1 + N) % N]) { let e = i, len = 1; while (flags[(e + 1) % N] && len < N) { e = (e + 1) % N; len++; } if (!best || len > best.len) best = { s: i, e, len }; }
  if (!best || best.len >= N - 3) return null;
  const P1 = out[(best.s - 1 + N) % N], P2 = out[(best.e + 1) % N], [a1, c1] = rel(P1), [a2, c2] = rel(P2);
  if (Math.sign(c1) === Math.sign(c2)) return null;
  const cm = (c1 + c2) / 2, rc = Math.abs(c1 - c2) / 2, a0 = Math.max(a1, a2), ra = rc * (t.oval || .75), arc = [];
  for (let k = 1; k < 14; k++) { const ph = Math.PI * k / 14, c = cm + Math.sign(c1) * rc * Math.cos(ph); arc.push(abs(a0 + ra * Math.sin(ph) + (Math.abs(c - c1) < Math.abs(c - c2) ? (a1 - a0) : (a2 - a0)) * (1 - Math.sin(ph)), c)); }
  const res = []; for (let i = (best.e + 1) % N; ; i = (i + 1) % N) { res.push(out[i]); if (i === (best.s - 1 + N) % N) break; }
  return [...res, ...arc];
}
// BATCH 1 (user 2026-11-29): "tail round at the end" -> the tail must end in FANNED FEATHERS. Same one-piece outline as the
// base (the rump flows smoothly into the tail, no lump or step), but the tail narrows a little past the rump and then SPREADS
// to a fan of feather tips; forked / wedge / streamer tails keep their own ends with the same smooth join.
function mergeTailFan(out, t) {
  const b = t.base, L0 = Math.hypot(t.tip[0] - b[0], t.tip[1] - b[1]) || 1, u = [(t.tip[0] - b[0]) / L0, (t.tip[1] - b[1]) / L0], n = [-u[1], u[0]];
  const rel = q => [(q[0] - b[0]) * u[0] + (q[1] - b[1]) * u[1], (q[0] - b[0]) * n[0] + (q[1] - b[1]) * n[1]], abs = (a, c) => [b[0] + u[0] * a + n[0] * c, b[1] + u[1] * a + n[1] * c];
  const A = Math.max(8, t.bw * .55), N = out.length, flags = out.map(q => { const [a, c] = rel(q); return a > -A && Math.abs(c) < t.bw * 1.3; });
  let best = null;
  for (let i = 0; i < N; i++) if (flags[i] && !flags[(i - 1 + N) % N]) { let e = i, len = 1; while (flags[(e + 1) % N] && len < N) { e = (e + 1) % N; len++; } if (!best || len > best.len) best = { s: i, e, len }; }
  if (!best || best.len >= N - 3) return null;
  const P1 = out[(best.s - 1 + N) % N], P2 = out[(best.e + 1) % N], [a1, c1] = rel(P1), [a2, c2] = rel(P2);
  if (Math.sign(c1) === Math.sign(c2)) return null;
  const L = (t.tt === "streamers" || t.tt === "racket") ? L0 * (1 - t.tf) : L0, M = 16;
  const w0 = Math.min(Math.abs(c1), Math.abs(c2)), wm = Math.min(Math.max(t.ew, L * .24) / 2, w0 * .82), we = wm * (t.tt === "fan" ? 1.9 : t.tt === "fork" ? 1.25 : 1.55);
  const half = (s, wa) => { let w = s < .42 ? wa + (wm - wa) * (1 - Math.cos(Math.PI * s / .42)) / 2 : wm + (we - wm) * Math.pow((s - .42) / .58, 1.15);   // rump -> slim waist -> spreading fan
    if (t.tt === "wedge") w = s < .42 ? w : wm * (1 - .55 * Math.pow((s - .42) / .58, 1.4)); return w; };
  const endAt = t.tt === "wedge" ? L * .86 : L - we * .18;
  const side = (a0, c0, sg, rev) => { const pts = []; for (let k = 1; k <= M; k++) { const s = k / M; pts.push(abs(a0 + (endAt - a0) * s, sg * half(s, Math.abs(c0)))); } return rev ? pts.reverse() : pts; };
  const s1 = Math.sign(c1), s2 = Math.sign(c2), end = [], W1 = half(1, Math.abs(c1));
  if (t.tt === "fork") end.push(abs(L, s1 * W1 * .7), abs(L - Math.max(W1 * 1.3, L * t.tf), 0), abs(L, s2 * W1 * .7));
  else if (t.tt === "wedge") { const K = 6; for (let k = 1; k < K; k++) { const c = s1 * W1 * (1 - 2 * k / K); end.push(abs(endAt + (L - endAt) * (1 - Math.pow(c / W1, 2)), c)); } }   // graduated: middle feathers longest
  else { const K = 7; for (let k = 0; k <= 2 * K; k++) { const c = s1 * W1 * (1 - k / K), tip = k % 2 === 1; end.push(abs(L - we * .25 * Math.pow(c / W1, 2) - (tip ? 0 : we * .16), c * .98)); } }   // fanned end: feather tips with small notches between
  const tail = [...side(a1, c1, s1, false), ...end, ...side(a2, c2, s2, true)], res = [];
  for (let i = (best.e + 1) % N; ; i = (i + 1) % N) { res.push(out[i]); if (i === (best.s - 1 + N) % N) break; }
  return [...res, ...tail];
}
function birdBounds(p) {
  const pts = [...p.outline];
  if (p.view === "side") { pts.push(p.beak.tip); if (p.wing_free && p.wing) pts.push(...p.wing); if (p.tail) pts.push(p.tail.tip); if (p.legs) pts.push(p.legs[1], [p.legs[1][0] + 10, p.legs[1][1] + 2]); }
  else if (p.feet) pts.push(...p.feet.map(q => [q[0], q[1] + 6]));
  const xs = pts.map(q => q[0]), ys = pts.map(q => q[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}
// ── COLOURS (Run 6): a colour sheet {colours: {crown, face, throat, neck, back, breast, belly, wing, cov, prim, tail, beak, legs, eye}, marks: [{mark, colour}]}
// painted as flat areas inside the one outline, placed by the category's measured body points
const _V = (a, b) => [b[0] - a[0], b[1] - a[1]], _L = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], _N = v => { const m = Math.hypot(v[0], v[1]) || 1; return [v[0] / m, v[1] / m]; };
function _side(P0, dir, towards, big = 3000) {   // the half of the plane on one side of the line through P0 along dir, the side containing `towards`
  const u = _N(dir); let n = [-u[1], u[0]]; if ((towards[0] - P0[0]) * n[0] + (towards[1] - P0[1]) * n[1] < 0) n = [-n[0], -n[1]];
  const r = new Path2D(); r.moveTo(P0[0] - u[0] * big, P0[1] - u[1] * big); r.lineTo(P0[0] + u[0] * big, P0[1] + u[1] * big); r.lineTo(P0[0] + u[0] * big + n[0] * big, P0[1] + u[1] * big + n[1] * big); r.lineTo(P0[0] - u[0] * big + n[0] * big, P0[1] - u[1] * big + n[1] * big); r.closePath(); return r; }
const _rgba = (c, a) => { const [r, g, b] = _hex(c); return `rgba(${r},${g},${b},${a})`; };
function headGeom(p) {
  const P = p.pts || {}, E = p.eye, Cr = P.crown || [E[0], E[1] - p.eye_r * 4], Na = P.nape || [E[0] - p.eye_r * 5, E[1]], T = P.throat || [E[0] + p.eye_r * 2, E[1] + p.eye_r * 4], B = P.beak_base || p.beak.base;
  const Hc = [(E[0] + Cr[0] + Na[0] + T[0]) / 4, (E[1] + Cr[1] + Na[1] + T[1]) / 4], Rh = Math.max(...[Cr, Na, T, B].map(q => Math.hypot(q[0] - Hc[0], q[1] - Hc[1]))) * 1.05;
  const ax = _N(_V(Na, B)), up = (() => { let n = [ax[1], -ax[0]]; if (n[1] > 0) n = [-n[0], -n[1]]; return n; })();
  return { P, E, Cr, Na, T, B, Hc, Rh, ax, up };
}
function paintAreas(ctx, p, sil, S, k) {
  const c = S.colours, mk = {}; (S.marks || []).forEach(m => mk[m.mark] = m.colour || "#222");
  const g = headGeom(p), { P, E, T, Na, B, Hc, Rh, ax, up } = g, er = p.eye_r, back = P.back, breast = P.breast, belly = P.belly;
  ctx.save(); ctx.clip(sil);
  // neck: in front of the back -> breast line
  if (back && breast) { ctx.fillStyle = c.neck; ctx.fill(_side(back, _V(back, breast), E)); }
  // underparts: below throat -> flank -> tail base; breast colour blending into the belly colour
  let under = null;
  if (breast && belly) {
    const Q1 = back ? _L(breast, back, .28) : breast, Q2 = back ? _L(belly, back, .38) : belly, Q3 = p.tail ? p.tail.base : [belly[0] - 60, belly[1] - 10];
    under = new Path2D(); under.moveTo(Q3[0] - 400, Q3[1] - 20); under.lineTo(Q3[0], Q3[1]); under.quadraticCurveTo(Q2[0], Q2[1], (Q2[0] + Q1[0]) / 2, (Q2[1] + Q1[1]) / 2); under.quadraticCurveTo(Q1[0], Q1[1], T[0], T[1]);
    under.lineTo(T[0] + 400, T[1]); under.lineTo(T[0] + 400, T[1] + 800); under.lineTo(Q3[0] - 400, Q3[1] + 800); under.closePath();
    const gr = ctx.createLinearGradient(breast[0], breast[1], ...(p.tail ? _L(belly, p.tail.base, .4) : belly)); gr.addColorStop(0, c.breast); gr.addColorStop(.35, c.breast); gr.addColorStop(.85, c.belly); gr.addColorStop(1, c.belly);
    ctx.fillStyle = gr; ctx.fill(under);
    if (mk.barring) { ctx.save(); ctx.clip(under); ctx.strokeStyle = _rgba(mk.barring, .28); ctx.lineWidth = er * .35; for (let y = T[1]; y < belly[1] + 40; y += er * 2.1) { ctx.beginPath(); ctx.moveTo(Q3[0] - 60, y); ctx.lineTo(T[0] + 60, y + 4); ctx.stroke(); } ctx.restore(); }
    if (mk.streaks) { ctx.save(); ctx.clip(under); ctx.fillStyle = _rgba(mk.streaks, .7); let sd = 11; const rnd = () => (sd = (sd * 9301 + 49297) % 233280) / 233280;
      for (let i = 0; i < 40; i++) { const q = [_L(belly, breast, rnd())[0] + (rnd() - .5) * 30, _L(T, belly, rnd() * .9)[1]]; ctx.beginPath(); ctx.ellipse(q[0], q[1], er * .35, er * .9, -.3, 0, 7); ctx.fill(); } ctx.restore(); }
    if (mk.vent && p.tail) { const q = _L(p.tail.base, belly, .3); ctx.fillStyle = mk.vent; ctx.beginPath(); ctx.ellipse(q[0], q[1] + er, er * 3, er * 2, 0, 0, 7); ctx.fill(); }
  }
  if (mk.scallop || mk.checker) { const col = mk.scallop || mk.checker; ctx.fillStyle = _rgba(col, .32); let sd = 5; const rnd = () => (sd = (sd * 9301 + 49297) % 233280) / 233280;
    for (let i = 0; i < 55; i++) { const q = [_L(p.tail ? p.tail.base : back, breast || E, rnd())[0], (back || E)[1] + rnd() * ((belly || E)[1] - (back || E)[1])]; ctx.beginPath(); ctx.arc(q[0], q[1], er * .28, 0, 7); ctx.fill(); } }
  // tail: everything behind the tail base
  if (p.tail && p.exact) { const u = _N(_V(p.tail.base, p.tail.tip)); ctx.fillStyle = c.tail; ctx.fill(_side(p.tail.base, [-u[1], u[0]], p.tail.tip)); }   // exact traces keep the tail in the outline
  if (p.tail) { const u = _N(_V(p.tail.base, p.tail.tip));
    if (mk.rumpband) { ctx.strokeStyle = mk.rumpband; ctx.lineWidth = p.tail.bw * .35; const n = [-u[1], u[0]], q = _L(p.tail.base, p.tail.tip, .02); ctx.beginPath(); ctx.moveTo(q[0] - n[0] * 80, q[1] - n[1] * 80); ctx.lineTo(q[0] + n[0] * 80, q[1] + n[1] * 80); ctx.stroke(); } }
  // head: a soft-edged face area, the crown above the eye line, the throat below it
  const soft = (col, clip) => { ctx.save(); if (clip) ctx.clip(clip); const gr = ctx.createRadialGradient(Hc[0], Hc[1], 0, Hc[0], Hc[1], Rh * 1.15); gr.addColorStop(0, col); gr.addColorStop(.72, col); gr.addColorStop(1, _rgba(col, 0)); ctx.fillStyle = gr; ctx.fillRect(Hc[0] - Rh * 2, Hc[1] - Rh * 2, Rh * 4, Rh * 4); ctx.restore(); };
  soft(c.face);
  soft(c.crown, _side([E[0] + up[0] * er * 1.1, E[1] + up[1] * er * 1.1], ax, [E[0] + up[0] * 50, E[1] + up[1] * 50]));
  soft(c.throat, _side(_L(E, T, .55), ax, [T[0] - up[0] * 50, T[1] - up[1] * 50]));
  const blob = (q, rx, ry, rot, col) => { ctx.fillStyle = col; ctx.beginPath(); ctx.ellipse(q[0], q[1], rx, ry, rot, 0, 7); ctx.fill(); }, rot = Math.atan2(ax[1], ax[0]);
  if (mk.bib || mk.gorget) blob(_L(T, breast || T, .25), Math.max(er * 3, Math.hypot(...(_V(T, breast || T))) * .35), er * 2.6, rot + .9, mk.bib || mk.gorget);
  if (mk.cheek) blob([E[0] - ax[0] * er * .6 - up[0] * er * 2.3, E[1] - ax[1] * er * .6 - up[1] * er * 2.3], er * 2.6, er * 1.9, rot, mk.cheek);
  if (mk.ear) blob([E[0] - ax[0] * er * 2.8 - up[0] * er * .9, E[1] - ax[1] * er * 2.8 - up[1] * er * .9], er * 2, er * 1.7, rot, mk.ear);
  if (mk.mask) blob(_L(E, B, .3), Math.hypot(...(_V(E, B))) * .75 + er * 2.4, er * 1.55, rot, mk.mask);
  if (mk.stripe || mk.brow) { const q = [E[0] + up[0] * er * 2 - ax[0] * er * 1.5, E[1] + up[1] * er * 2 - ax[1] * er * 1.5]; blob(q, Math.hypot(...(_V(Na, B))) * .48, er * .6, rot, mk.stripe || mk.brow); }
  if (mk.chinstrap) { ctx.strokeStyle = mk.chinstrap; ctx.lineWidth = er * .8; ctx.beginPath(); ctx.moveTo(...T); ctx.quadraticCurveTo(...[E[0] - ax[0] * er * 4 - up[0] * er * 3, E[1] - ax[1] * er * 4 - up[1] * er * 3], ...[Na[0], Na[1] - up[1] * er]); ctx.stroke(); }
  if (mk.ring && back && breast) { const a = _L(Na, back, .3), b = _L(T, breast, .35); ctx.strokeStyle = mk.ring; ctx.lineWidth = er * 1.3; ctx.beginPath(); ctx.moveTo(a[0] - 5, a[1] - 5); ctx.lineTo(b[0] + 5, b[1] + 5); ctx.stroke(); }
  if (mk.eyeskin) blob(E, er * 2.3, er * 2.1, 0, mk.eyeskin);
  ctx.restore();
}
function paintWing(ctx, p, sil, S, lw) {   // wing colour, coverts (front part), flight feathers (tip), wing bar, speculum
  if (!p.wing) return; const c = S.colours, mk = {}; (S.marks || []).forEach(m => mk[m.mark] = m.colour || "#222");
  const w = smoothPath(p.wing), sh = p.wing[0], tip = p.wing.reduce((a, q) => Math.hypot(q[0] - sh[0], q[1] - sh[1]) > Math.hypot(a[0] - sh[0], a[1] - sh[1]) ? q : a, sh), ax = _V(sh, tip), n = [-ax[1], ax[0]];
  ctx.save(); if (sil) ctx.clip(sil); ctx.fillStyle = c.wing; ctx.fill(w); ctx.save(); ctx.clip(w);
  ctx.fillStyle = c.cov; ctx.fill(_side(_L(sh, tip, .42), n, sh));
  ctx.fillStyle = c.prim; ctx.fill(_side(_L(sh, tip, .68), n, tip));
  if (mk.speculum) { const q = _L(sh, tip, .52); ctx.fillStyle = mk.speculum; ctx.beginPath(); ctx.ellipse(q[0], q[1], Math.hypot(...ax) * .1, Math.hypot(...ax) * .12, 0, 0, 7); ctx.fill(); }
  if (mk.wingbar) { const q = _L(sh, tip, .38), u = _N(n); ctx.strokeStyle = mk.wingbar; ctx.lineWidth = Math.max(1.5, Math.hypot(...ax) * .04); ctx.beginPath(); ctx.moveTo(q[0] - u[0] * 40, q[1] - u[1] * 40); ctx.lineTo(q[0] + u[0] * 40, q[1] + u[1] * 40); ctx.stroke(); }
  ctx.restore(); ctx.strokeStyle = "rgba(0,0,0,.13)"; ctx.lineWidth = lw * .5; ctx.stroke(w); ctx.restore();
}
// ── SIGNATURE FEATURES: [{feature, size, colour, colour2}] from the colour sheet. Each is one hand-drawn piece placed by the
// bird's own head / bill / tail points. layer "back" = drawn before the body (the head or body hides its root), "front" = on top.
const FEAT_SIZE = { small: .7, medium: 1, large: 1.35 };
function featureParts(p, S) {
  const out = [], has = n => ((S && S.features) || []).some(e => e.feature === n);
  const fs = ((S && S.features) || []).filter(e => !(e.feature === "train" && has("lyre_tail")) && e.feature !== "long_tail" && !(p.exact && /^(crest_|crown_bristles|topknot|ear_tufts)/.test(e.feature)));   // long_tail lengthens the bird's own tail (drawBird); exact traces already have their crest
  if (!fs.length) return out;
  if (p.view !== "side") {   // face-on owls: only ear tufts
    for (const F of fs) if (F.feature === "ear_tufts" && p.ears) { const z = FEAT_SIZE[F.size] || 1, er = p.eye_r;
      const tufts = p.ears.map(e => { const sg = e[0] < 180 ? -1 : 1; return [[e[0] - sg * er * 2.2, e[1] + er * 1.5], [e[0] + sg * er * 1.6 * z, e[1] - er * 4.2 * z], [e[0] + sg * er * 1.2, e[1] + er * 2.2]]; });
      out.push({ layer: "back", ext: tufts.map(t => t[1]), draw: (ctx, lw) => { for (const t of tufts) { ctx.fillStyle = F.colour; ctx.beginPath(); ctx.moveTo(...t[0]); ctx.quadraticCurveTo((t[0][0] + t[1][0]) / 2, t[1][1] + 6, ...t[1]); ctx.quadraticCurveTo((t[1][0] + t[2][0]) / 2, (t[1][1] + t[2][1]) / 2 + 4, ...t[2]); ctx.closePath(); ctx.fill(); } } }); }
    return out;
  }
  const g = headGeom(p), { Hc, Rh, ax, up, T } = g, Hp = (a, u) => [Hc[0] + ax[0] * a * Rh + up[0] * a * 0 + up[0] * u * Rh, Hc[1] + ax[1] * a * Rh + up[1] * u * Rh];
  const dir = th => _N([up[0] * Math.cos(th) - ax[0] * Math.sin(th), up[1] * Math.cos(th) - ax[1] * Math.sin(th)]);   // th > 0 leans back
  const add = (q, v, k) => [q[0] + v[0] * k, q[1] + v[1] * k], edge = (ctx, c, lw) => { ctx.strokeStyle = _dk(c, .35); ctx.lineWidth = lw * .6; ctx.stroke(); };
  const P = p.pts || {}, bk = p.beak, bL = Math.hypot(bk.tip[0] - bk.base[0], bk.tip[1] - bk.base[1]) || 1, bu = _N(_V(bk.base, bk.tip)), bDown = [-bu[1], bu[0]], bUp = [bu[1], -bu[0]];
  const tl = p.tail, tu = tl ? _N(_V(tl.base, tl.tip)) : [-1, .3], tLen = tl ? Math.hypot(tl.tip[0] - tl.base[0], tl.tip[1] - tl.base[1]) : Rh * 3, tb = tl ? tl.base : (P.belly || Hc);
  let sd = 7; const rnd = () => (sd = (sd * 9301 + 49297) % 233280) / 233280;
  for (const F of fs) {
    const z = FEAT_SIZE[F.size] || 1, c1 = F.colour, c2 = F.colour2 || F.colour;
    switch (F.feature) {
      case "crest_spike": { const b1 = Hp(.4, .75), pk = Hp(-.8 - .45 * z, 1.05 + .5 * z), b2 = Hp(-.85, .3);   // one smooth swept-back crest
        out.push({ layer: "back", ext: [pk], draw: ctx => { ctx.fillStyle = c1; ctx.beginPath(); ctx.moveTo(...b1); ctx.bezierCurveTo(...Hp(.15, 1.1 + .3 * z), ...Hp(-.35 - .2 * z, 1.2 + .5 * z), ...pk);
          ctx.bezierCurveTo(...Hp(-.75, .85 + .2 * z), ...Hp(-.9, .55), ...b2); ctx.lineTo(...Hc); ctx.closePath(); ctx.fill(); } }); break; }
      case "crest_shaggy": { const b1 = Hp(.4, .75), pk = Hp(-.7 - .45 * z, 1.1 + .45 * z), q1 = Hp(-1.05 - .45 * z, .75 + .3 * z), q2 = Hp(-1.1 - .35 * z, .35 + .12 * z), b2 = Hp(-.85, .05);   // swept crest ending in pointed tufts
        out.push({ layer: "back", ext: [pk, q1, q2], draw: ctx => { ctx.fillStyle = c1; ctx.beginPath(); ctx.moveTo(...b1); ctx.bezierCurveTo(...Hp(.15, 1.1 + .25 * z), ...Hp(-.3 - .2 * z, 1.15 + .45 * z), ...pk);
          ctx.quadraticCurveTo(...Hp(-.65, .95), ...Hp(-.78, .78)); ctx.lineTo(...q1); ctx.quadraticCurveTo(...Hp(-.85, .55), ...Hp(-.88, .45)); ctx.lineTo(...q2); ctx.quadraticCurveTo(...Hp(-.85, .2), ...b2); ctx.lineTo(...Hc); ctx.closePath(); ctx.fill(); } }); break; }
      case "crest_fan": { const root = Hp(-.1, .75), L = Rh * (1.05 + .45 * z), sh = [];
        for (let i = 0; i < 9; i++) { const th = -.5 + i * .13; sh.push(add(root, dir(th), L * (.9 + .1 * Math.cos(th * 3)))); }
        out.push({ layer: "back", ext: sh, draw: (ctx, lw) => { ctx.strokeStyle = c1; ctx.lineWidth = Math.max(lw * .9, Rh * .05); ctx.lineCap = "round"; for (const q of sh) { ctx.beginPath(); ctx.moveTo(...root); ctx.lineTo(...q); ctx.stroke(); }
          for (const q of sh) { ctx.fillStyle = c2; ctx.beginPath(); ctx.ellipse(q[0], q[1], Rh * .14, Rh * .2, Math.atan2(q[1] - root[1], q[0] - root[0]) + Math.PI / 2, 0, 7); ctx.fill(); } } }); break; }
      case "crest_curved": { const leaves = [];
        for (let i = 4; i >= 0; i--) { const bp = Hp(.35 - i * .25, .7 - i * .05), dv = dir(-.15 + i * .28), L = Rh * (1.15 + .55 * z) * (1 - i * .07), n = [-dv[1], dv[0]], w = Rh * .2;
          const tip = add(add(bp, dv, L), ax, Rh * .35), cc = add(bp, dv, L * .75); leaves.push({ bp, tip, cc, n, w, L }); }
        out.push({ layer: "back", ext: leaves.map(l => l.tip), draw: (ctx, lw) => { for (const l of leaves) { const pa = new Path2D(); pa.moveTo(...add(l.bp, l.n, -l.w)); pa.quadraticCurveTo(...add(l.cc, l.n, -l.w * 1.1), ...l.tip); pa.quadraticCurveTo(...add(l.cc, l.n, l.w * 1.1), ...add(l.bp, l.n, l.w)); pa.closePath();
          ctx.fillStyle = c1; ctx.fill(pa); ctx.save(); ctx.clip(pa); ctx.fillStyle = c2; ctx.beginPath(); ctx.arc(l.tip[0], l.tip[1], l.L * .22, 0, 7); ctx.fill(); ctx.restore(); ctx.strokeStyle = _dk(c1, .25); ctx.lineWidth = lw * .5; ctx.stroke(pa); } } }); break; }
      case "crown_bristles": { const root = Hp(-.05, .7), br = [];
        for (let i = 0; i < 34; i++) { const th = -.75 + rnd() * 1.7, L = Rh * (.95 + .5 * z) * (.7 + rnd() * .45); br.push(add(root, dir(th), L)); }
        out.push({ layer: "back", ext: br, draw: (ctx, lw) => { ctx.lineCap = "round"; for (const q of br) { ctx.strokeStyle = c1; ctx.lineWidth = Math.max(lw * .7, Rh * .045); ctx.beginPath(); ctx.moveTo(...root); ctx.lineTo(...q); ctx.stroke(); ctx.fillStyle = c2; ctx.beginPath(); ctx.arc(q[0], q[1], Math.max(lw * .7, Rh * .05), 0, 7); ctx.fill(); } } }); break; }
      case "topknot": { const b0 = Hp(.45, .7), cA = Hp(.25, 1.9 + .5 * z), e = Hp(.85 + .25 * z, 1.65 + .4 * z);
        out.push({ layer: "back", ext: [cA, e], draw: (ctx, lw) => { ctx.strokeStyle = c1; ctx.lineCap = "round"; ctx.lineWidth = Rh * .1; ctx.beginPath(); ctx.moveTo(...b0); ctx.quadraticCurveTo(...cA, ...e); ctx.stroke();
          ctx.fillStyle = c1; ctx.beginPath(); ctx.ellipse(e[0], e[1] + Rh * .1, Rh * .3 * z, Rh * .17 * z, Math.atan2(ax[1], ax[0]) + .9, 0, 7); ctx.fill(); } }); break; }
      case "ear_tufts": { const b1 = Hp(.2, .7), b2 = Hp(-.65, .5), tip = Hp(-.3, 1.4 + .4 * z);
        out.push({ layer: "back", ext: [tip], draw: ctx => { ctx.fillStyle = c1; ctx.beginPath(); ctx.moveTo(...b1); ctx.quadraticCurveTo(...Hp(0, 1.2), ...tip); ctx.quadraticCurveTo(...Hp(-.5, 1), ...b2); ctx.closePath(); ctx.fill(); } }); break; }
      case "nape_plumes": { const root = Hp(-.7, .35), pl = [0, 1].map(i => [Hp(-1.7, .1 - i * .3), Hp(-2.4 - 1.2 * z + i * .3, -.5 - i * .35)]);
        out.push({ layer: "back", ext: pl.map(q => q[1]), draw: (ctx, lw) => { ctx.strokeStyle = c1; ctx.lineCap = "round"; ctx.lineWidth = Math.max(lw, Rh * .08); for (const [cc, e] of pl) { ctx.beginPath(); ctx.moveTo(...root); ctx.quadraticCurveTo(...cc, ...e); ctx.stroke(); } } }); break; }
      case "comb": { const a = Hp(.65, .6), b = Hp(-.55, .75), r = Rh * .23 * z, bumps = [0, 1, 2, 3, 4].map(i => add(_L(a, b, i / 4), up, r * (.9 + .5 * Math.sin(i / 4 * Math.PI))));
        out.push({ layer: "back", ext: bumps.map(q => add(q, up, r)), draw: ctx => { ctx.fillStyle = c1; ctx.beginPath(); ctx.moveTo(...a); for (const q of bumps) ctx.lineTo(...q); ctx.lineTo(...b); ctx.lineTo(...Hc); ctx.closePath(); ctx.fill(); for (const q of bumps) { ctx.beginPath(); ctx.arc(q[0], q[1], r, 0, 7); ctx.fill(); } } }); break; }
      case "wattle": { const A = _L(bk.base, T, .45), w = Rh * .32 * z, dn = [-up[0], -up[1]], bot = add(A, dn, Rh * (.75 + .35 * z));
        out.push({ layer: "front", ext: [bot], draw: (ctx, lw) => { ctx.fillStyle = c1; ctx.beginPath(); ctx.moveTo(...add(A, ax, -w * .5)); ctx.bezierCurveTo(...add(add(A, ax, -w * 1.2), dn, Rh * .6), ...add(bot, ax, -w * .9), ...bot); ctx.bezierCurveTo(...add(bot, ax, w * .9), ...add(add(A, ax, w * 1.1), dn, Rh * .5), ...add(A, ax, w * .5)); ctx.closePath(); ctx.fill(); edge(ctx, c1, lw); } }); break; }
      case "snood": { const s0 = add(bk.base, up, Rh * .12), cc = add(add(s0, bu, bL * .35), up, Rh * .15), e = add(add(s0, bu, bL * .5), up, -Rh * (.8 * z + .4));
        out.push({ layer: "front", ext: [e], draw: (ctx, lw) => { ctx.strokeStyle = c1; ctx.lineCap = "round"; ctx.lineWidth = Rh * .16; ctx.beginPath(); ctx.moveTo(...s0); ctx.quadraticCurveTo(...cc, ...e); ctx.stroke(); } }); break; }
      case "helmet": { const a = Hp(.65, .35), pk = Hp(-.1, 1.35 + .65 * z), b = Hp(-.7, .45);
        out.push({ layer: "back", ext: [pk], draw: (ctx, lw) => { ctx.fillStyle = c1; ctx.beginPath(); ctx.moveTo(...a); ctx.quadraticCurveTo(...Hp(.55, 1.25 + .5 * z), ...pk); ctx.quadraticCurveTo(...Hp(-.65, 1.15 + .3 * z), ...b); ctx.lineTo(...Hc); ctx.closePath(); ctx.fill(); edge(ctx, c1, lw); } }); break; }
      case "casque": { const z0 = z;   // a horn ON the upper bill: its foot follows the bill's real top edge (worked out when drawn, after the bill is placed)
        const pk0 = add(bk.base, bUp, Math.max(bk.depth, bL * .12) * (.75 + .45 * z) + bk.depth);
        out.push({ layer: "front", ext: [pk0], draw: (ctx, lw) => { const b = p.beak, L = Math.hypot(b.tip[0] - b.base[0], b.tip[1] - b.base[1]) || 1, u = _N(_V(b.base, b.tip)), nD = [-u[1], u[0]], nU = [u[1], -u[0]];
          const h = Math.max(Math.min(b.depth, L * 1.1), L * .09, 2.4), cv = b.bt === "hook" ? .06 : (b.bc || 0), th = s => b.bt === "hook" ? h * (1 - .55 * s) : h * (1 - .86 * s);
          const top = s => add(add(b.base, u, L * s), nD, cv * L * s * s - th(Math.max(0, s)) / 2 + 1), hg = Math.max(h, L * .12) * (.75 + .45 * z0), at = (s, k) => add(top(s), nU, hg * k);
          ctx.fillStyle = c1; ctx.beginPath(); ctx.moveTo(...top(-.1)); ctx.quadraticCurveTo(...at(0, 1.1), ...at(.18, 1)); ctx.quadraticCurveTo(...at(.42, 1), ...at(.5, .55)); ctx.quadraticCurveTo(...at(.58, .2), ...top(.62));
          for (let s = .6; s >= -.1; s -= .04) ctx.lineTo(...top(s)); ctx.closePath(); ctx.fill(); edge(ctx, c1, lw); } }); break; }
      case "bill_knob": { const r = Math.min(bk.depth, bL * .4) * .28 * z, q = add(add(bk.base, bUp, Math.min(bk.depth, bL * .4) * .35), bu, r * 1.1);
        out.push({ layer: "front", ext: [add(q, bUp, r)], draw: ctx => { ctx.fillStyle = c1; ctx.beginPath(); ctx.arc(q[0], q[1], r, 0, 7); ctx.fill(); } }); break; }
      case "throat_sac": { const q = _L(T, P.breast || T, .3), rx = Rh * .5 * z, ry = Rh * .75 * z;   // shown deflated: a bare coloured throat patch (the balloon is only for display)
        out.push({ layer: "front", ext: [], draw: (ctx, lw, sil) => { ctx.save(); if (sil) ctx.clip(sil); ctx.fillStyle = c1; ctx.beginPath(); ctx.ellipse(q[0], q[1], rx, ry, Math.atan2(ax[1], ax[0]) + 1.2, 0, 7); ctx.fill(); ctx.restore(); } }); break; }
      case "ruff": { const lobes = [];
        for (let i = 0; i < 9; i++) { const th = Math.PI * (.95 + i * .075), dv = _N([ax[0] * Math.cos(th) + up[0] * Math.sin(th), ax[1] * Math.cos(th) + up[1] * Math.sin(th)]); lobes.push({ q: add(Hc, dv, Rh * (1 + .2 * z)), dv }); }
        out.push({ layer: "front", ext: lobes.map(l => add(l.q, l.dv, Rh * .55 * z)), draw: (ctx, lw) => { for (const l of lobes) { const a = Math.atan2(l.dv[1], l.dv[0]);
          ctx.fillStyle = c1; ctx.beginPath(); ctx.ellipse(l.q[0], l.q[1], Rh * .55 * z, Rh * .3, a, 0, 7); ctx.fill(); const o = add(l.q, l.dv, Rh * .32 * z); ctx.fillStyle = c2; ctx.beginPath(); ctx.ellipse(o[0], o[1], Rh * .22 * z, Rh * .24, a, 0, 7); ctx.fill(); } } }); break; }
      case "train": { const dv = _N([tu[0], Math.max(tu[1], .15)]), n = [-dv[1], dv[0]], Lt = Math.max(tLen * 3, Rh * 9) * z, w0 = (tl ? tl.bw : Rh) * .38, w1 = Rh * .9 * z;   // long train: widest near the middle, narrowing to a rounded end, drooping to the ground
        const S0 = add(tb, dv, -Rh * .5), E0 = add(S0, dv, Lt), droop = s => Rh * 2.2 * z * s * s, wid = s => w0 + (w1 - w0) * Math.sin(Math.PI * Math.min(1, s / .9) * .5) - w1 * .35 * Math.max(0, (s - .55) / .45) ** 2;
        const side = (sg, s) => add(add(_L(S0, E0, s), n, sg * wid(s)), [0, 1], droop(s));
        const outline = []; for (let i = 0; i <= 16; i++) outline.push(side(1, i / 16)); for (let a = 1; a < 6; a++) { const th = Math.PI / 2 - a * Math.PI / 6, e = add(E0, [0, 1], droop(1)); outline.push([e[0] + dv[0] * wid(1) * Math.cos(th) + n[0] * wid(1) * Math.sin(th), e[1] + dv[1] * wid(1) * Math.cos(th) + n[1] * wid(1) * Math.sin(th)]); } for (let i = 16; i >= 0; i--) outline.push(side(-1, i / 16));
        const spots = []; for (let r = 0; r < 9; r++) { const s = .25 + r * .085; for (const o of r % 2 ? [-.45, .45] : [0]) spots.push({ q: _L(side(-1, s), side(1, s), (o + 1) / 2), s }); }
        out.push({ layer: "back", ext: outline, draw: (ctx, lw) => { const pa = smoothPath(outline); ctx.fillStyle = c1; ctx.fill(pa); ctx.save(); ctx.clip(pa);
          ctx.strokeStyle = "rgba(0,0,0,.12)"; ctx.lineWidth = lw * .6; for (const o of [-.6, -.2, .2, .6]) { ctx.beginPath(); ctx.moveTo(...S0); for (let i = 1; i <= 12; i++) ctx.lineTo(..._L(side(-1, i / 12), side(1, i / 12), (o + 1) / 2)); ctx.stroke(); }
          for (const sp of spots) { const r0 = wid(sp.s) * .32, an = Math.atan2(dv[1], dv[0]); ctx.fillStyle = _dk(c1, .25); ctx.beginPath(); ctx.ellipse(sp.q[0], sp.q[1], r0 * 1.35, r0 * 1.05, an, 0, 7); ctx.fill(); ctx.fillStyle = c2; ctx.beginPath(); ctx.ellipse(sp.q[0], sp.q[1], r0 * .95, r0 * .75, an, 0, 7); ctx.fill(); ctx.fillStyle = "#1a2a5a"; ctx.beginPath(); ctx.arc(sp.q[0], sp.q[1], r0 * .38, 0, 7); ctx.fill(); }
          ctx.restore(); ctx.strokeStyle = "rgba(0,0,0,.2)"; ctx.lineWidth = lw * .6; ctx.stroke(pa); } }); break; }
      case "long_tail": { const n = [-tu[1], tu[0]], Lt = tLen * (1.1 + .8 * z), w = Math.max(tl ? tl.ew * .75 : 0, tl ? tl.bw * .3 : 0, Rh * .45), fe = [-1, 1].map(sg => { const e = add(add(tb, tu, Lt * (sg < 0 ? 1 : .88)), [0, 1], Lt * .06); return { e, sg }; });
        out.push({ layer: "back", ext: fe.map(f => f.e), draw: (ctx, lw) => { for (const { e, sg } of fe) { const mid = add(_L(tb, e, .5), n, sg * w * .3); ctx.fillStyle = sg < 0 ? c1 : _dk(c1, .12); ctx.beginPath(); ctx.moveTo(...add(tb, n, w)); ctx.quadraticCurveTo(...add(mid, n, w * .8), ...e); ctx.quadraticCurveTo(...add(mid, n, -w * .8), ...add(tb, n, -w)); ctx.closePath(); ctx.fill();
          ctx.strokeStyle = c2; ctx.lineWidth = lw * .5; ctx.beginPath(); ctx.moveTo(...tb); ctx.quadraticCurveTo(...mid, ...e); ctx.stroke(); } } }); break; }
      case "lyre_tail": { const n = [-tu[1], tu[0]], upv = n[1] < 0 ? n : [-n[0], -n[1]], Lt = Math.max(tLen * 1.8, Rh * 6) * z;
        const outer = [1, -.35].map(k => ({ c: add(add(tb, tu, Lt * .55), upv, Lt * .05 * k), e: add(add(tb, tu, Lt * (k > 0 ? .7 : 1)), upv, Lt * .55 * k), k })), fil = [];
        for (let i = 0; i < 9; i++) fil.push(add(add(tb, tu, Lt * (.85 + .1 * Math.sin(i))), upv, Lt * (.4 - i * .09)));
        out.push({ layer: "back", ext: [...outer.map(o => o.e), ...fil], draw: (ctx, lw) => { ctx.lineCap = "round"; ctx.strokeStyle = _rgba(c2, .8); ctx.lineWidth = lw * .7; for (const q of fil) { ctx.beginPath(); ctx.moveTo(...tb); ctx.quadraticCurveTo(..._L(tb, q, .5), ...q); ctx.stroke(); }
          for (const o of outer) { ctx.strokeStyle = c1; ctx.lineWidth = Rh * .38; ctx.beginPath(); ctx.moveTo(...tb); ctx.quadraticCurveTo(...o.c, ...o.e); ctx.stroke(); ctx.fillStyle = c1; ctx.beginPath(); ctx.arc(o.e[0], o.e[1] + (o.k > 0 ? Rh * .3 : -Rh * .3), Rh * .35, 0, 7); ctx.fill(); } } }); break; }
      case "back_plumes": { const root = P.back || Hc, end0 = tl ? tl.tip : add(root, tu, Rh * 4), pl = [];
        for (let i = 0; i < 9; i++) pl.push({ c: add(_L(root, end0, .5), [0, 1], -Rh * .3 + i * Rh * .12), e: add(add(end0, tu, Rh * (1 + 1.3 * z) * (.7 + rnd() * .5)), [0, 1], Rh * (.2 + i * .14)) });
        out.push({ layer: "front", ext: pl.map(q => q.e), draw: (ctx, lw) => { ctx.strokeStyle = _rgba(c1, .85); ctx.lineCap = "round"; ctx.lineWidth = Math.max(lw * .8, Rh * .07); for (const q of pl) { ctx.beginPath(); ctx.moveTo(...add(root, tu, Rh * .4)); ctx.quadraticCurveTo(...q.c, ...q.e); ctx.stroke(); } } }); break; }
      case "flank_plumes": { const root = P.belly ? _L(P.belly, tb, .5) : tb, pl = [], Lp = Rh * (5 + 2.5 * z);
        for (let i = 0; i < 16; i++) { const a = -.15 + i * .045; pl.push({ c: add(add(root, tu, Lp * .45), [0, 1], -Rh * .5 + i * Rh * .05), e: add(add(root, _N([tu[0], tu[1] + a * 3 + .3]), Lp * (.8 + rnd() * .3)), [0, 1], Rh * i * .12) }); }
        out.push({ layer: "back", ext: pl.map(q => q.e), draw: (ctx, lw) => { ctx.lineCap = "round"; for (const q of pl) { const gr = ctx.createLinearGradient(root[0], root[1], q.e[0], q.e[1]); gr.addColorStop(0, c1); gr.addColorStop(1, _rgba(c2, .7)); ctx.strokeStyle = gr; ctx.lineWidth = Math.max(lw, Rh * .13); ctx.beginPath(); ctx.moveTo(...root); ctx.quadraticCurveTo(...q.c, ...q.e); ctx.stroke(); } } }); break; }
    }
  }
  return out;
}
// ── PLATE STYLE (opt.style = "plate"): the look of an old ornithological plate on top of the same shapes and colours:
// painted light from above, short feather strokes following the body, scalloped coverts, separate overlapping flight
// feathers, feather lines in the tail, and a thin sepia ink line round everything.
const _mix = (a, b, t) => { const A = _hex(a), B = _hex(b); return "#" + A.map((v, i) => Math.round(v + (B[i] - v) * t).toString(16).padStart(2, "0")).join(""); };
const _lt = (c, t) => _mix(c, "#fffaf0", t);
function plateMute(S) {   // watercolour tones: a little less saturated, a touch warmer
  const m = c => { if (!c || c[0] !== "#") return c; const [r, g, b] = _hex(c), y = (r + g + b) / 3; return _mix("#" + [r, g, b].map(v => Math.round(v + (y - v) * .18).toString(16).padStart(2, "0")).join(""), "#8a7a60", .08); };
  const C = {}; for (const k in S.colours) C[k] = m(S.colours[k]);
  return { ...S, colours: C, marks: (S.marks || []).map(x => ({ ...x, colour: m(x.colour) })), features: (S.features || []).map(x => ({ ...x, colour: m(x.colour), colour2: m(x.colour2) })) };
}
function plateVolume(ctx, p, silAll, lw) {   // rounded form: darker towards the edges (many soft strokes on the edge, clipped inside), light on the upper breast
  const [x0, y0, x1, y1] = birdBounds(p), sz = Math.max(x1 - x0, y1 - y0);
  ctx.save(); ctx.clip(silAll);
  for (let i = 0; i < 6; i++) { ctx.strokeStyle = `rgba(45,28,12,${.045 + i * .012})`; ctx.lineWidth = sz * (.11 - i * .017); ctx.stroke(silAll); }
  const P = p.pts || {}, hl = P.breast && P.back ? _L(P.back, P.breast, .55) : [(x0 + x1) / 2, y0 + (y1 - y0) * .35];
  const g = ctx.createRadialGradient(hl[0], hl[1] - sz * .05, 1, hl[0], hl[1], sz * .38); g.addColorStop(0, "rgba(255,250,236,.28)"); g.addColorStop(1, "rgba(255,250,236,0)"); ctx.fillStyle = g; ctx.fillRect(x0 - 10, y0 - 10, x1 - x0 + 20, y1 - y0 + 20);
  ctx.restore();
}
function platePerch(ctx, p, lw, water) {   // what the bird stands on, plate-style: a branch, or a few strokes of water for swimmers
  const [x0, y0, x1, y1] = birdBounds(p), sz = x1 - x0;
  if (water || !p.legs) { const P = p.pts || {}, y = (P.belly || [0, y1])[1] - sz * .02; ctx.save(); ctx.lineCap = "round";
    for (let i = 0; i < 5; i++) { ctx.strokeStyle = `rgba(90,120,135,${.35 - i * .05})`; ctx.lineWidth = lw * (1.6 - i * .2); ctx.beginPath(); ctx.moveTo(x0 - sz * (.1 - i * .03), y + i * sz * .025); ctx.quadraticCurveTo((x0 + x1) / 2, y + i * sz * .025 + sz * .01, x1 + sz * (.05 - i * .02), y + i * sz * .025); ctx.stroke(); }
    ctx.restore(); return; }
  const f = p.legs[1], th = Math.max(4, sz * .045), a = [f[0] - sz * .55, f[1] + th * .7 + sz * .07], b = [f[0] + sz * .5, f[1] + th * .7 - sz * .05];
  ctx.save(); ctx.lineCap = "round";
  ctx.strokeStyle = "#5e4530"; ctx.lineWidth = th; ctx.beginPath(); ctx.moveTo(...a); ctx.quadraticCurveTo(f[0], f[1] + th * .9, ...b); ctx.stroke();
  ctx.strokeStyle = "rgba(255,240,215,.35)"; ctx.lineWidth = th * .25; ctx.beginPath(); ctx.moveTo(a[0], a[1] - th * .25); ctx.quadraticCurveTo(f[0], f[1] + th * .65, b[0], b[1] - th * .25); ctx.stroke();
  ctx.strokeStyle = "rgba(30,18,8,.35)"; ctx.lineWidth = lw * .6; for (let i = 0; i < 9; i++) { const q = _L(a, b, .08 + i * .1); ctx.beginPath(); ctx.moveTo(q[0] - th * .3, q[1] + th * .05); ctx.lineTo(q[0] + th * .5, q[1] + th * .2); ctx.stroke(); }
  ctx.strokeStyle = "#5e4530"; ctx.lineWidth = th * .45; const t0 = _L(a, b, .2); ctx.beginPath(); ctx.moveTo(...t0); ctx.quadraticCurveTo(t0[0] - sz * .05, t0[1] + sz * .12, t0[0] - sz * .14, t0[1] + sz * .16); ctx.stroke();
  ctx.restore();
}
function plateBody(ctx, p, sil, S, lw) {
  const P = p.pts || {}, tb = p.tail ? p.tail.base : (P.belly || p.eye), dir = _N(_V(p.eye, tb)), n = [-dir[1], dir[0]], [x0, y0, x1, y1] = birdBounds(p);
  ctx.save(); ctx.clip(sil);
  const g = ctx.createRadialGradient(x0 + (x1 - x0) * .55, y0 + (y1 - y0) * .2, 2, x0 + (x1 - x0) * .55, y0 + (y1 - y0) * .2, Math.max(x1 - x0, y1 - y0) * .8);
  let sd = 17; const rnd = () => (sd = (sd * 9301 + 49297) % 233280) / 233280, step = Math.max(2.6, (x1 - x0) / 75);
  ctx.lineCap = "round";
  for (let y = y0; y < y1; y += step) for (let x = x0; x < x1; x += step) {   // short curved feather strokes, pointing tailwards
    const q = [x + (rnd() - .5) * step, y + (rnd() - .5) * step], L = step * (1 + rnd() * .6), c = [q[0] + dir[0] * L * .5 + n[0] * L * .15, q[1] + dir[1] * L * .5 + n[1] * L * .15];
    ctx.strokeStyle = rnd() < .5 ? "rgba(30,18,8,.09)" : "rgba(255,248,230,.1)"; ctx.lineWidth = lw * .45; ctx.beginPath(); ctx.moveTo(...q); ctx.quadraticCurveTo(...c, q[0] + dir[0] * L, q[1] + dir[1] * L); ctx.stroke(); }
  ctx.restore();
}
function plateWing(ctx, p, sil, S, lw) {
  if (!p.wing) return; const c = S ? S.colours : { wing: BIRD_COL.wing, cov: BIRD_COL.wing, prim: _dk(BIRD_COL.wing, .2) }, w = smoothPath(p.wing), sh = p.wing[0];
  const tip = p.wing.reduce((a, q) => Math.hypot(q[0] - sh[0], q[1] - sh[1]) > Math.hypot(a[0] - sh[0], a[1] - sh[1]) ? q : a, sh), ax = _V(sh, tip), L = Math.hypot(...ax), u = _N(ax), n = [-u[1], u[0]];
  const across = p.wing.map(q => (q[0] - sh[0]) * n[0] + (q[1] - sh[1]) * n[1]), cMin = Math.min(...across), cMax = Math.max(...across), Wd = cMax - cMin, at = (s, c2) => [sh[0] + u[0] * L * s + n[0] * c2, sh[1] + u[1] * L * s + n[1] * c2];
  ctx.save(); if (sil) ctx.clip(sil); ctx.fillStyle = c.wing; ctx.fill(w); ctx.save(); ctx.clip(w);
  ctx.fillStyle = c.cov; ctx.fill(_side(at(.45, 0), n, sh));
  ctx.lineWidth = lw * .6;
  for (let r = 0; r < 3; r++) { const s = .1 + r * .11; for (let c2 = cMin + Wd * .1; c2 < cMax; c2 += Wd * .16) {   // covert scallops: rows of rounded feather tips
    const q = at(s + (c2 / Wd) * .05, c2), rr = Math.max(2, Wd * .09); ctx.strokeStyle = "rgba(25,15,5,.18)"; ctx.beginPath(); ctx.arc(q[0], q[1], rr, Math.atan2(u[1], u[0]) - 1.3, Math.atan2(u[1], u[0]) + 1.3); ctx.stroke();
    ctx.strokeStyle = _rgba(_lt(c.cov, .45), .7); ctx.lineWidth = lw * .9; ctx.beginPath(); ctx.arc(q[0] - u[0] * lw, q[1] - u[1] * lw, rr * .8, Math.atan2(u[1], u[0]) - 1, Math.atan2(u[1], u[0]) + 1); ctx.stroke(); } }
  for (let j = 0; j < 3; j++) { const q = at(.52 + j * .06, cMax - Wd * (.22 + j * .05)); ctx.fillStyle = _dk(c.wing, .08 * j); ctx.beginPath(); ctx.ellipse(q[0], q[1], L * .2, Wd * .2, Math.atan2(u[1], u[0]), 0, 7); ctx.fill(); ctx.strokeStyle = _rgba(_lt(c.wing, .45), .75); ctx.lineWidth = lw * .9; ctx.stroke(); }   // tertials, pale-edged
  for (let j = 6; j >= 0; j--) { const s = .6 + j * .045, q = at(s, cMin + Wd * (.15 + j * .1)), len = L * (.42 - j * .015);   // primaries: long overlapping feathers to the tip
    ctx.fillStyle = _dk(c.prim, .05 * (j % 2)); ctx.beginPath(); ctx.ellipse(q[0] + u[0] * len * .3, q[1] + u[1] * len * .3, len * .55, Wd * .12, Math.atan2(u[1], u[0]) + .04, 0, 7); ctx.fill();
    ctx.strokeStyle = _rgba(_lt(c.prim, .4), .6); ctx.lineWidth = lw * .6; ctx.stroke(); ctx.strokeStyle = "rgba(20,12,5,.22)"; ctx.beginPath(); ctx.moveTo(...at(s - .05, cMin + Wd * (.15 + j * .1))); ctx.lineTo(...at(Math.min(1, s + .35), cMin + Wd * (.15 + j * .1))); ctx.stroke(); }
  ctx.restore(); ctx.strokeStyle = "rgba(60,38,20,.3)"; ctx.lineWidth = lw * .5; ctx.stroke(w); ctx.restore();
}
function drawBird(ctx, d, W, H, f = {}, col = BIRD_COL, opt = {}) {
  const PLATE = opt.style === "plate", S = opt.sheet && PLATE ? plateMute(opt.sheet) : opt.sheet; if (S) col = { ...BIRD_COL, body: S.colours.back, wing: S.colours.wing, beak: S.colours.beak, legs: S.colours.legs, pouch: ((S.features || []).find(e => e.feature === "pouch") || {}).colour || S.colours.throat, disc: S.colours.face, iris: S.colours.eye };
  if (S && d.view === "front") col.body = S.colours.breast;   // face-on owls show their front
  { const lt = S && (S.features || []).find(e => e.feature === "long_tail"); if (lt && d.view === "side" && !d.exact && !["streamers", "fork", "racket", "none"].includes(f.tt)) f = { ...f, t: (f.t || 1) * ({ small: 1.3, medium: 1.6, large: 2 }[lt.size] || 1.6), tt: f.tt === "round" ? "wedge" : f.tt }; }
  const p = birdParts(d, f), FE = S ? featureParts(p, S) : [], fx = FE.flatMap(e => e.ext), pad = opt.pad ?? .08;
  let [x0, y0, x1, y1] = birdBounds(p); for (const q of fx) { x0 = Math.min(x0, q[0]); y0 = Math.min(y0, q[1]); x1 = Math.max(x1, q[0]); y1 = Math.max(y1, q[1]); }
  const featOf = n => S && (S.features || []).find(e => e.feature === n), drawFE = layer => FE.filter(e => e.layer === layer).forEach(e => { ctx.save(); e.draw(ctx, lw, sil); ctx.restore(); });
  const k = opt.k || Math.min(W * (1 - 2 * pad) / (x1 - x0), H * (1 - 2 * pad) / (y1 - y0));
  ctx.save(); ctx.translate(W / 2 - (x0 + x1) / 2 * k, H / 2 - (y0 + y1) / 2 * k); ctx.scale(k, k);
  const fanOut = !(p.tail || f.tailStyle === "round_rump") || p.view !== "side" ? null : f.tailStyle === "fan" ? mergeTailFan(p.outline, p.tail) : f.tailStyle === "tip" ? mergeTailTip(p.outline, p.tail) : f.tailStyle === "round_rump" && d.tail ? roundRump(p.outline, { ...d.tail, oval: f.rumpOval }) : null;
  const lw = 1.4 / k, sil = fanOut ? smoothPath(fanOut) : smoothPath(p.outline), tailP = p.tail && !p.exact && !fanOut ? smoothPath(tailShape(p.tail, Math.sign(_area(p.outline)))) : null, silAll = new Path2D();
  silAll.addPath(sil); if (tailP) silAll.addPath(tailP);
  const drawTail = () => { if (!tailP) return; const tc = S ? S.colours.tail : col.body, t = p.tail, u = _N(_V(t.base, t.tip)), n = [-u[1], u[0]], L = Math.hypot(...(_V(t.base, t.tip)));
    ctx.fillStyle = tc; ctx.fill(tailP); ctx.save(); ctx.clip(tailP); ctx.strokeStyle = "rgba(0,0,0,.16)"; ctx.lineWidth = lw * .7;
    if (t.tt !== "fork") for (const o of [-.28, .28]) { const w = Math.max(t.ew, L * .2) * o; ctx.beginPath(); ctx.moveTo(t.base[0] + u[0] * L * .3 + n[0] * w, t.base[1] + u[1] * L * .3 + n[1] * w); ctx.lineTo(t.base[0] + u[0] * L * .98 + n[0] * w * 1.1, t.base[1] + u[1] * L * .98 + n[1] * w * 1.1); ctx.stroke(); }
    if (opt.style === "plate") { ctx.save(); ctx.clip(tailP); for (let k2 = -3; k2 <= 3; k2++) { const w = Math.max(t.ew, L * .26) * k2 / 7; ctx.strokeStyle = k2 % 2 ? "rgba(255,248,230,.25)" : "rgba(25,15,5,.25)"; ctx.lineWidth = lw * .55; ctx.beginPath(); ctx.moveTo(t.base[0] + u[0] * L * .15 + n[0] * w * .6, t.base[1] + u[1] * L * .15 + n[1] * w * .6); ctx.lineTo(t.base[0] + u[0] * L * 1.02 + n[0] * w, t.base[1] + u[1] * L * 1.02 + n[1] * w); ctx.stroke(); } ctx.restore(); }
    ctx.restore(); ctx.strokeStyle = PLATE ? "rgba(60,38,20,.32)" : "rgba(0,0,0,.22)"; ctx.lineWidth = lw * (PLATE ? .5 : .6); ctx.stroke(tailP); };
  const leg = (dx, c) => { if (!p.legs || f.penguinFeet || f.penguinLegs) return; const [a, b] = p.legs, w = Math.max(1.6, Math.min(3.2, Math.hypot(b[0] - a[0], b[1] - a[1]) * .07)) * (f.legW || 1);
    ctx.save(); ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.strokeStyle = c; ctx.lineWidth = w;
    ctx.beginPath(); ctx.moveTo(a[0] + dx, a[1]); ctx.lineTo(b[0] + dx, b[1]); ctx.stroke();
    if (f.thigh) { const k2 = _L(a, b, .42), tw = w * f.thigh; ctx.fillStyle = col.body; ctx.beginPath(); ctx.moveTo(a[0] + dx - tw, a[1] - 4); ctx.quadraticCurveTo(a[0] + dx - tw * 1.1, (a[1] + k2[1]) / 2, k2[0] + dx - w * .6, k2[1]); ctx.lineTo(k2[0] + dx + w * .6, k2[1]); ctx.quadraticCurveTo(a[0] + dx + tw * 1.1, (a[1] + k2[1]) / 2, a[0] + dx + tw, a[1] - 4); ctx.closePath(); ctx.fill(); }   // feathered upper leg
    const toe = Math.max(5, w * 3.2) * (f.footK || 1); ctx.lineWidth = w * .75;
    if (f.webbed) { ctx.fillStyle = c; ctx.beginPath(); ctx.moveTo(b[0] + dx - toe * .35, b[1] - w * .4); ctx.lineTo(b[0] + dx + toe * 1.05, b[1] + w * .2); ctx.lineTo(b[0] + dx + toe * .75, b[1] + w * 1.1); ctx.lineTo(b[0] + dx - toe * .3, b[1] + w * .9); ctx.closePath(); ctx.fill(); }   // webbed foot
    else { ctx.beginPath(); ctx.moveTo(b[0] + dx, b[1]); ctx.lineTo(b[0] + dx + toe, b[1] + .5); ctx.moveTo(b[0] + dx, b[1]); ctx.lineTo(b[0] + dx - toe * .55, b[1] + .5); ctx.stroke(); }
    ctx.restore(); };
  const penguinLegs = () => { if (!f.penguinLegs) return; const OL = fanOut || p.outline, xs = OL.map(q => q[0]), ys = OL.map(q => q[1]), P = p.pts || {}, cx = (P.belly || [(Math.min(...xs) + Math.max(...xs)) / 2])[0], W = (Math.max(...xs) - Math.min(...xs)), H = Math.max(...ys) - Math.min(...ys), by = Math.max(...ys);
    ctx.save(); ctx.fillStyle = col.body; for (const ox of [-W * .1, W * .08]) { ctx.beginPath(); ctx.ellipse(cx + ox, by - H * .02, W * .11, H * .11, 0, 0, 7); ctx.fill(); }
    ctx.fillStyle = col.legs; for (const ox of [-W * .1, W * .08]) { ctx.beginPath(); ctx.ellipse(cx + ox + W * .07, by + H * .07, W * .13, H * .03, 0, 0, 7); ctx.fill(); } ctx.restore(); };
  const penguinFeet = () => { if (!f.penguinFeet) return; const OL = fanOut || p.outline, xs = OL.map(q => q[0]), P = p.pts || {}, cx = (P.belly || [(Math.min(...xs) + Math.max(...xs)) / 2])[0], fl = (Math.max(...xs) - Math.min(...xs)) * .2;
    let by = -1e9; for (let i = 0, j = OL.length - 1; i < OL.length; j = i++) { const a = OL[i], b = OL[j]; if ((a[0] - cx) * (b[0] - cx) <= 0 && a[0] !== b[0]) by = Math.max(by, a[1] + (b[1] - a[1]) * (cx - a[0]) / (b[0] - a[0])); }   // the body's underside right below the belly point
    ctx.save(); ctx.fillStyle = col.legs; for (const [ox, sh] of [[-fl * .25, .25], [fl * .2, 0]]) { ctx.globalAlpha = 1 - sh; ctx.beginPath(); ctx.ellipse(cx + ox + fl * .3, by - fl * .05, fl * .55, fl * .17, 0, 0, 7); ctx.fill(); } ctx.restore(); };   // flat feet tucked under the body
  const shade = () => { const g = ctx.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, "rgba(255,255,255,.16)"); g.addColorStop(.45, "rgba(255,255,255,0)"); g.addColorStop(1, "rgba(0,0,0,.22)");
    ctx.save(); ctx.clip(silAll); ctx.fillStyle = g; ctx.fillRect(x0 - 5, y0 - 5, x1 - x0 + 10, y1 - y0 + 10); ctx.restore(); };
  if (p.view === "side") {
    if (PLATE && opt.perch !== false) platePerch(ctx, p, lw, !p.legs);
    leg(-4, _dk(col.legs, .25));
    const drawBill = (front) => {    { const b = [...p.beak.base], t = p.beak.tip, L = Math.hypot(t[0] - b[0], t[1] - b[1]), u = [(t[0] - b[0]) / L, (t[1] - b[1]) / L]; let edge = null;
        for (let s = -25; s <= Math.min(25, L * .8); s += .5) { const q = [b[0] + u[0] * s, b[1] + u[1] * s]; if (_inside(p.outline, q)) edge = s; }
        { const n = [-u[1], u[0]], sh = Math.max(1.2, Math.min(p.beak.depth, L * .5) * .35); p.beak = { ...p.beak, base: [b[0] + n[0] * sh, b[1] + n[1] * sh] }; b[0] = p.beak.base[0]; b[1] = p.beak.base[1]; }   // the marked point is the TOP of the bill at the forehead: centre the bill below it
      if (edge !== null) { const nb = [b[0] + u[0] * (edge - 1), b[1] + u[1] * (edge - 1)]; p.beak = { ...p.beak, base: nb, tip: [nb[0] + u[0] * (L - edge + 1), nb[1] + u[1] * (L - edge + 1)] }; }   // root on the face, same length past it
        { const n = [-u[1], u[0]], hb = Math.min(p.beak.depth, L * 1.1) / 2; let sh = 0;   // n points down for a right-facing bill
          while (sh < hb && !_inside(p.outline, [p.beak.base[0] - u[0] * 4 - n[0] * (hb - sh), p.beak.base[1] - u[1] * 4 - n[1] * (hb - sh)])) sh += .5;
          if (sh > 0) p.beak = { ...p.beak, base: [p.beak.base[0] + n[0] * sh, p.beak.base[1] + n[1] * sh], tip: [p.beak.tip[0] + n[0] * sh, p.beak.tip[1] + n[1] * sh] }; } }
      const bk = beakPath(p.beak.base, p.beak.tip, p.beak.depth, p.beak.bt, p.beak.bc);
      { const B = p.beak.base, T = p.beak.tip, L = Math.hypot(T[0] - B[0], T[1] - B[1]) || 1, u = [(T[0] - B[0]) / L, (T[1] - B[1]) / L], n = [-u[1], u[0]], R = [B[0] - u[0] * 1.5, B[1] - u[1] * 1.5], big = 4000;
        const cl = new Path2D(); cl.moveTo(R[0] + n[0] * big, R[1] + n[1] * big); cl.lineTo(R[0] - n[0] * big, R[1] - n[1] * big); cl.lineTo(R[0] - n[0] * big + u[0] * big, R[1] - n[1] * big + u[1] * big); cl.lineTo(R[0] + n[0] * big + u[0] * big, R[1] + n[1] * big + u[1] * big); cl.closePath();
        ctx.save(); ctx.clip(cl); }   // nothing of the bill behind the face edge is drawn (it poked out above small heads: ibises)
      if (p.beak.bt === "pouch") {   // pelicans: a pale skin pouch with the thin upper bill along its top
        ctx.fillStyle = col.pouch || "#c9b48f"; ctx.fill(bk); ctx.strokeStyle = _dk(col.pouch || "#c9b48f", .35); ctx.lineWidth = lw * .7; ctx.stroke(bk);
        const up = beakPath(p.beak.base, p.beak.tip, p.beak.depth, "hook", .02); ctx.save(); ctx.clip(bk); ctx.fillStyle = col.beak; ctx.fill(up); ctx.restore(); }
      else { ctx.fillStyle = col.beak; ctx.fill(bk); ctx.strokeStyle = _dk(col.beak, PLATE ? .3 : .4); ctx.lineWidth = lw * (PLATE ? .5 : .7); ctx.stroke(bk); }
      if (S) { const mk = {}; (S.marks || []).forEach(m => mk[m.mark] = m.colour); const B = p.beak.base, T = p.beak.tip;
        ctx.save(); ctx.clip(bk);
        { const bb = featOf("bill_bands"); if (bb) { const nn = [-(T[1] - B[1]), T[0] - B[0]]; ctx.fillStyle = bb.colour; ctx.fill(_side(_L(B, T, .38), nn, T)); ctx.fillStyle = bb.colour2; ctx.fill(_side(_L(B, T, .78), nn, T)); } }
        if (mk.lowerbill) { const u = _N(_V(B, T)), n = [-u[1], u[0]]; ctx.fillStyle = mk.lowerbill; ctx.fill(_side(B, u, [B[0] + n[0] * 50, B[1] + n[1] * 50])); }
        if (mk.beaktip) { ctx.fillStyle = mk.beaktip; ctx.fill(_side(_L(B, T, .7), [-(T[1] - B[1]), T[0] - B[0]], T)); }
        if (mk.gullspot) { const q = _L(B, T, .8); ctx.fillStyle = mk.gullspot; ctx.beginPath(); ctx.arc(q[0], q[1] + p.beak.depth * .25, p.beak.depth * .22, 0, 7); ctx.fill(); }
        ctx.restore(); }
      if (PLATE) { const B = p.beak.base, T = p.beak.tip, n = [-(T[1] - B[1]), T[0] - B[0]], nn = _N(n), g = ctx.createLinearGradient(B[0] - nn[0] * p.beak.depth * .5, B[1] - nn[1] * p.beak.depth * .5, B[0] + nn[0] * p.beak.depth * .5, B[1] + nn[1] * p.beak.depth * .5);
        g.addColorStop(0, "rgba(255,250,236,.35)"); g.addColorStop(.45, "rgba(255,250,236,0)"); g.addColorStop(1, "rgba(30,18,8,.25)"); ctx.save(); ctx.clip(bk); ctx.fillStyle = g; ctx.fillRect(Math.min(B[0], T[0]) - 40, Math.min(B[1], T[1]) - 40, Math.abs(T[0] - B[0]) + 80, Math.abs(T[1] - B[1]) + 80); ctx.restore(); }
      ctx.restore();
  };
    if (p.beak.bt !== "pouch" && !f.owlFace) drawBill(false);   // behind the body: the head covers the bill's root, so it always joins the face
    drawFE("back"); drawTail();
    if (PLATE && S && typeof document !== "undefined") {   // colour areas painted on a half-size layer and laid back softly: watercolour edges, no hard joins
      const m = ctx.getTransform(), cw = ctx.canvas.width, ch = ctx.canvas.height, R = 2.2, off = document.createElement("canvas"); off.width = Math.ceil(cw / R); off.height = Math.ceil(ch / R);
      const oc = off.getContext("2d"); oc.fillStyle = col.body; oc.fillRect(0, 0, off.width, off.height); oc.setTransform(m.a / R, m.b / R, m.c / R, m.d / R, m.e / R, m.f / R); paintAreas(oc, p, sil, S, k);
      ctx.save(); ctx.clip(sil); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high"; ctx.drawImage(off, 0, 0, cw, ch); ctx.restore(); }
    else { ctx.fillStyle = col.body; ctx.fill(sil);
      if (S) paintAreas(ctx, p, sil, S, k); }
    if (S && (S.marks || []).some(m => m.mark === "crest") && !FE.length) { const g = headGeom(p), cc = S.marks.find(m => m.mark === "crest").colour || S.colours.crown, b1 = _L(g.Cr, g.Na, .05), b2 = _L(g.Cr, g.Na, .75), tp = [g.Cr[0] + g.up[0] * g.Rh * .9 - g.ax[0] * g.Rh * .8, g.Cr[1] + g.up[1] * g.Rh * .9 - g.ax[1] * g.Rh * .8];
      ctx.fillStyle = cc; ctx.beginPath(); ctx.moveTo(b1[0], b1[1] + 2); ctx.quadraticCurveTo(b1[0] - 2, tp[1] + 6, tp[0], tp[1]); ctx.quadraticCurveTo(b2[0], b2[1] - 4, b2[0], b2[1] + 3); ctx.closePath(); ctx.fill(); }
    if (p.tail && (p.tail.tt === "streamers" || p.tail.tt === "racket")) {   // long thin tail feathers past the tail (bee-eaters, tropicbirds, motmots)
      const t = p.tail, L = Math.hypot(t.tip[0] - t.base[0], t.tip[1] - t.base[1]), u = [(t.tip[0] - t.base[0]) / L, (t.tip[1] - t.base[1]) / L], n = [-u[1], u[0]], from = L * (1 - t.tf) - t.ew * .5;
      ctx.save(); ctx.strokeStyle = S ? S.colours.tail : col.body; ctx.lineCap = "round"; ctx.lineWidth = Math.max(1.3, t.ew * .16);
      for (const o of [-.12, .12]) { ctx.beginPath(); ctx.moveTo(t.base[0] + u[0] * from + n[0] * o * t.ew, t.base[1] + u[1] * from + n[1] * o * t.ew); ctx.lineTo(t.tip[0] + n[0] * o * t.ew * .4, t.tip[1] + n[1] * o * t.ew * .4); ctx.stroke(); }
      if (t.tt === "racket") { ctx.fillStyle = S ? S.colours.tail : col.body; ctx.beginPath(); ctx.ellipse(t.tip[0] - u[0] * t.ew * .4, t.tip[1] - u[1] * t.ew * .4, t.ew * .55, t.ew * .32, Math.atan2(u[1], u[0]), 0, 7); ctx.fill(); }
      ctx.restore(); }
    if (opt.style === "plate") { plateBody(ctx, p, sil, S, lw); plateWing(ctx, p, p.wing_free ? null : silAll, S, lw); }
    else if (S) paintWing(ctx, p, p.wing_free ? null : silAll, S, lw);
    else if (p.wing) { const w = smoothPath(p.wing); ctx.save(); ctx.clip(silAll); ctx.fillStyle = col.wing; ctx.fill(w); ctx.strokeStyle = _dk(col.wing, .3); ctx.lineWidth = lw * .8; ctx.stroke(w); ctx.restore(); }
    if (PLATE) { plateVolume(ctx, p, silAll, lw); ctx.strokeStyle = "rgba(60,38,20,.32)"; ctx.lineWidth = lw * .5; ctx.stroke(sil); }
    else shade();
    if (p.beak.bt === "pouch") drawBill(true);
    drawFE("front");
    leg(0, col.legs); penguinFeet(); penguinLegs();
    if (f.owlFace) {   // BATCH 2c: side-on owl with its face turned to the viewer - round facial disc, two eyes, small hooked bill
      const g = headGeom(p), R = g.Rh * .82, C = [g.Hc[0] + g.ax[0] * R * .15, g.Hc[1] + g.ax[1] * R * .15 + R * .05], er2 = R * .26, disc = col.disc || "#d2b894";
      ctx.fillStyle = disc; ctx.beginPath(); ctx.ellipse(C[0], C[1], R, R * 1.02, 0, 0, 7); ctx.fill(); ctx.strokeStyle = _dk(disc.startsWith("#") ? disc : "#d2b894", .45); ctx.lineWidth = Math.max(lw, R * .07); ctx.stroke();
      for (const sx of [-1, 1]) { const ex2 = C[0] + sx * R * .4, ey2 = C[1] - R * .1; ctx.fillStyle = "#1a1410"; ctx.beginPath(); ctx.arc(ex2, ey2, er2, 0, 7); ctx.fill(); ctx.fillStyle = "rgba(255,255,255,.85)"; ctx.beginPath(); ctx.arc(ex2 + er2 * .3, ey2 - er2 * .3, er2 * .25, 0, 7); ctx.fill(); }
      ctx.fillStyle = col.beak; ctx.beginPath(); ctx.moveTo(C[0] - R * .1, C[1] + R * .05); ctx.quadraticCurveTo(C[0], C[1] - R * .02, C[0] + R * .1, C[1] + R * .05); ctx.quadraticCurveTo(C[0] + R * .05, C[1] + R * .3, C[0], C[1] + R * .38); ctx.quadraticCurveTo(C[0] - R * .05, C[1] + R * .3, C[0] - R * .1, C[1] + R * .05); ctx.fill();
      ctx.restore(); return; }
    const [ex, ey] = p.eye, er = p.eye_r, irisCol = S && S.colours.eye, light = irisCol && _hex(irisCol).reduce((a, v) => a + v, 0) > 240;
    ctx.fillStyle = light ? irisCol : "#111"; ctx.beginPath(); ctx.arc(ex, ey, er, 0, 7); ctx.fill();
    if (light) { ctx.fillStyle = "#0c0c0c"; ctx.beginPath(); ctx.arc(ex, ey, er * .5, 0, 7); ctx.fill(); }
    ctx.fillStyle = "rgba(255,255,255,.9)"; ctx.beginPath(); ctx.arc(ex + er * .35, ey - er * .35, er * .3, 0, 7); ctx.fill();
  } else {   // face-on (owls): crown and back colour on top, breast down the middle with bars or streaks, wings down each side,
             // a two-lobed facial disc with a dark rim, pale brows in a V over the eyes, big eyes, hooked beak, feathered feet
    drawFE("back");
    const c = S ? S.colours : null, mk = {}; ((S && S.marks) || []).forEach(m => mk[m.mark] = m.colour);
    const [eL, eR] = p.eyes, er = p.eye_r, dc = p.disc, gap = Math.abs(eR[0] - eL[0]), by = p.belly[1], cx = 180;
    ctx.fillStyle = col.body; ctx.fill(sil);
    ctx.save(); ctx.clip(sil);
    if (c) { const g = ctx.createLinearGradient(0, dc.c[1] - dc.ry * 1.4, 0, dc.c[1] + dc.ry * .4); g.addColorStop(0, c.crown); g.addColorStop(.6, c.crown); g.addColorStop(1, _rgba(c.crown, 0)); ctx.fillStyle = g; ctx.fillRect(cx - 200, dc.c[1] - 200, 400, 200 + dc.ry * .4);
      const g2 = ctx.createLinearGradient(0, dc.c[1] + dc.ry, 0, by); g2.addColorStop(0, c.breast); g2.addColorStop(1, c.belly); ctx.fillStyle = g2; ctx.fillRect(cx - 200, dc.c[1] + dc.ry * .6, 400, by);
      const pat = mk.barring || mk.streaks || _dk(c.breast, .45);   // owls always show some chest pattern
      ctx.fillStyle = _rgba(pat.startsWith("#") ? pat : "#3a2a1a", mk.barring || mk.streaks ? .55 : .3);
      let sd = 3; const rnd = () => (sd = (sd * 9301 + 49297) % 233280) / 233280;
      for (let y = dc.c[1] + dc.ry * 1.05; y < by - 4; y += er * .9) for (let x = cx - gap * 1.6 + (Math.round(y) % 2) * er; x < cx + gap * 1.6; x += er * 1.8) {
        ctx.beginPath(); if (mk.streaks && !mk.barring) ctx.ellipse(x + rnd() * 2, y, er * .14, er * .45, 0, 0, 7); else ctx.ellipse(x + rnd() * 2, y, er * .55, er * .13, 0, 0, 7); ctx.fill(); }
      if (mk.bib) { ctx.fillStyle = mk.bib; ctx.beginPath(); ctx.ellipse(cx, dc.c[1] + dc.ry * 1.02, gap * .7, er * 1.1, 0, 0, 7); ctx.fill(); } }
    for (const sg of [-1, 1]) { const [sx, sy] = p.shoulders[sg < 0 ? 0 : 1], w = new Path2D();   // wings down each side, with a few feather edges
      w.moveTo(sx - sg * 2, sy - 22); w.quadraticCurveTo(sx + sg * 8, (sy + by) / 2, cx + sg * Math.abs(sx - cx) * .5, by + 4); w.lineTo(sx + sg * 40, by + 4); w.lineTo(sx + sg * 40, sy - 22); w.closePath();
      ctx.fillStyle = col.wing; ctx.fill(w); ctx.save(); ctx.clip(w); ctx.strokeStyle = "rgba(0,0,0,.18)"; ctx.lineWidth = lw * .7;
      for (let k = 1; k <= 4; k++) { const yy = sy + (by - sy) * k / 5; ctx.beginPath(); ctx.moveTo(sx - sg * 30, yy - 6); ctx.quadraticCurveTo(sx, yy + 4, sx + sg * 30, yy - 2); ctx.stroke(); }
      if (c) { ctx.fillStyle = _rgba(c.belly, .5); for (let k = 0; k < 6; k++) { ctx.beginPath(); ctx.arc(sx + sg * (4 + (k % 2) * 8), sy + 10 + k * (by - sy) / 7, er * .22, 0, 7); ctx.fill(); } }
      ctx.restore(); ctx.strokeStyle = "rgba(0,0,0,.16)"; ctx.lineWidth = lw * .6; ctx.stroke(w); }
    const R = gap * .66, disc = new Path2D(); for (const [ex, ey] of p.eyes) { disc.moveTo(ex + R, ey + R * .12); disc.ellipse(ex, ey + R * .12, R, R * 1.08, 0, 0, Math.PI * 2); }   // two-lobed facial disc
    ctx.fillStyle = col.disc; ctx.fill(disc, "nonzero"); ctx.strokeStyle = mk.disk || _dk(col.disc, .45); ctx.lineWidth = er * .38; ctx.stroke(disc);
    ctx.fillStyle = col.disc; ctx.fill(disc, "nonzero");   // repaint so the rim shows only on the outside edge
    ctx.restore(); shade();
    ctx.strokeStyle = "rgba(245,240,228,.85)"; ctx.lineCap = "round"; ctx.lineWidth = er * .32;   // pale brows in a V from the bill over each eye
    for (const [ex, ey] of p.eyes) { const sg = ex < cx ? -1 : 1; ctx.beginPath(); ctx.moveTo(cx, p.beak[1] - er * 1.5); ctx.quadraticCurveTo(ex - sg * er * .2, ey - er * 1.9, ex + sg * er * 1.5, ey - er * 1.4); ctx.stroke(); }
    for (const [ex, ey] of p.eyes) { ctx.fillStyle = "#1a1410"; ctx.beginPath(); ctx.arc(ex, ey, er * 1.2, 0, 7); ctx.fill(); ctx.fillStyle = col.iris; ctx.beginPath(); ctx.arc(ex, ey, er, 0, 7); ctx.fill();
      ctx.fillStyle = "#0c0c0c"; ctx.beginPath(); ctx.arc(ex, ey, er * .55, 0, 7); ctx.fill(); ctx.fillStyle = "rgba(255,255,255,.9)"; ctx.beginPath(); ctx.arc(ex + er * .3, ey - er * .3, er * .2, 0, 7); ctx.fill(); }
    const [bx, bY] = p.beak, bw = er * .5; ctx.fillStyle = col.beak; ctx.beginPath(); ctx.moveTo(bx - bw, bY - bw * 2.4); ctx.quadraticCurveTo(bx, bY - bw * 3, bx + bw, bY - bw * 2.4); ctx.quadraticCurveTo(bx + bw * .6, bY - bw * .4, bx, bY + bw * .8); ctx.quadraticCurveTo(bx - bw * .6, bY - bw * .4, bx - bw, bY - bw * 2.4); ctx.fill();
    if (p.feet && f.owlLegs) p.feet = p.feet.map(([fx]) => { let by = -1e9; for (let i = 0, j = p.outline.length - 1; i < p.outline.length; j = i++) { const a = p.outline[i], b = p.outline[j]; if ((a[0] - fx) * (b[0] - fx) <= 0 && a[0] !== b[0]) by = Math.max(by, a[1] + (b[1] - a[1]) * (fx - a[0]) / (b[0] - a[0])); } return [fx, by + er * .9]; });   // feet at the body's lower edge, legs showing below it
    if (p.feet && f.owlLegs) for (const [fx, fy] of p.feet) { const w = er * .8, top = fy - er * 3; ctx.fillStyle = c ? c.belly : _dk(col.body.startsWith("#") ? col.body : "#8c7b66", -.12); ctx.strokeStyle = "rgba(0,0,0,.45)"; ctx.lineWidth = lw * 1.1;
      ctx.beginPath(); ctx.moveTo(fx - w, top); ctx.quadraticCurveTo(fx - w * 1.2, fy - er * .8, fx - w * .8, fy); ctx.lineTo(fx + w * .8, fy); ctx.quadraticCurveTo(fx + w * 1.2, fy - er * .8, fx + w, top); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.strokeStyle = "rgba(0,0,0,.14)"; for (let k2 = 1; k2 < 4; k2++) { ctx.beginPath(); ctx.moveTo(fx - w * .7, top + (fy - top) * k2 / 4); ctx.quadraticCurveTo(fx, top + (fy - top) * k2 / 4 + er * .25, fx + w * .7, top + (fy - top) * k2 / 4); ctx.stroke(); } }   // feathered legs
    if (p.feet) { const K = f.footK || 1; for (const [fx, fy] of p.feet) {   // feathered toes gripping, with dark talons (K = foot size)
      ctx.fillStyle = c ? c.belly : col.body; ctx.beginPath(); ctx.ellipse(fx, fy - 2, er * .7 * K, er * .5 * K, 0, 0, 7); ctx.fill();
      for (const a of [-.5, -.17, .17, .5]) { const tx = fx + Math.sin(a) * er * .9 * K, ty = fy + er * .25 * K; ctx.fillStyle = c ? c.belly : col.body; ctx.beginPath(); ctx.ellipse(tx, ty, er * .22 * K, er * .36 * K, a, 0, 7); ctx.fill();
        ctx.strokeStyle = "#2a2420"; ctx.lineCap = "round"; ctx.lineWidth = Math.max(1.4, er * .14 * K); ctx.beginPath(); ctx.moveTo(tx + Math.sin(a) * er * .15 * K, ty + er * .3 * K); ctx.quadraticCurveTo(tx + Math.sin(a) * er * .35 * K, ty + er * .55 * K, tx + Math.sin(a) * er * .2 * K - er * .1, ty + er * .7 * K); ctx.stroke(); } } }
  }
  ctx.restore();
}
